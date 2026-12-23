#!/usr/bin/env python3
"""Read-only image integrity screening (Bik / ORI / EMBO workflow). Requires Pillow >= 9.1."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


def require_pillow():
    try:
        from PIL import Image, ImageOps
        from PIL.Image import Transpose
        return Image, ImageOps, Transpose
    except ImportError:
        raise ValueError("image checks require Pillow >= 9.1 (pip install 'Pillow>=9.1')") from None


def collect_images(paths: list[Path]) -> list[Path]:
    found: list[Path] = []
    for p in paths:
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in IMAGE_EXTS:
                    found.append(child)
        elif p.is_file():
            found.append(p)
        else:
            raise ValueError(f"path not found: {p}")
    return found


def load_rgba(path: Path):
    Image, ImageOps, _ = require_pillow()
    with Image.open(path) as src:
        if getattr(src, "n_frames", 1) != 1 or src.mode not in ("RGB", "RGBA", "L", "LA", "P"):
            raise ValueError(f"{path.name}: provide a single-frame 8-bit display image")
        return ImageOps.exif_transpose(src).convert("RGBA")


def dihedral_variants(img, Transpose):
    return [
        ("original", img),
        ("flip_horizontal", img.transpose(Transpose.FLIP_LEFT_RIGHT)),
        ("flip_vertical", img.transpose(Transpose.FLIP_TOP_BOTTOM)),
        ("rotate_90_ccw", img.transpose(Transpose.ROTATE_90)),
        ("rotate_180", img.transpose(Transpose.ROTATE_180)),
        ("rotate_270_ccw", img.transpose(Transpose.ROTATE_270)),
        ("transpose", img.transpose(Transpose.TRANSPOSE)),
        ("transverse", img.transpose(Transpose.TRANSVERSE)),
    ]


def dhash64(img) -> int:
    Image, _, _ = require_pillow()
    resample = getattr(Image, "Resampling", Image).LANCZOS
    gray = img.convert("L").resize((9, 8), resample)
    px = list(gray.getdata())
    bits = 0
    for row in range(8):
        offset = row * 9
        for col in range(8):
            bits = (bits << 1) | (1 if px[offset + col] < px[offset + col + 1] else 0)
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def cmd_exact_dups(args) -> dict:
    _, _, Transpose = require_pillow()
    files = collect_images(args.paths)
    if len(files) < 2:
        raise ValueError("provide at least two images or a directory containing >= 2 images")
    loaded = [(f, load_rgba(f)) for f in files]
    findings = []
    pairs_checked = 0
    for i in range(len(loaded)):
        p1, im1 = loaded[i]
        variants = [(lbl, v.size, v.tobytes()) for lbl, v in dihedral_variants(im1, Transpose)]
        for j in range(i + 1, len(loaded)):
            p2, im2 = loaded[j]
            pairs_checked += 1
            b2 = im2.tobytes()
            matches = [lbl for lbl, sz, b1 in variants if sz == im2.size and b1 == b2]
            if matches:
                findings.append({
                    "image_a": p1.name,
                    "image_b": p2.name,
                    "size_a": list(im1.size),
                    "size_b": list(im2.size),
                    "matched_transforms": matches,
                })
    return {
        "institution": "Elisabeth Bik / ORI / EMBO",
        "check": "exact-dups",
        "images_checked": len(files),
        "pairs_checked": pairs_checked,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Disclosed shared control panels or identical placeholder exports during drafting.",
        ],
        "next_step": "Verify sample IDs, uncropped raw acquisitions, and whether shared controls are disclosed in the caption.",
    }


def cmd_near_dups(args) -> dict:
    _, _, Transpose = require_pillow()
    files = collect_images(args.paths)
    if len(files) < 2:
        raise ValueError("provide at least two images or a directory containing >= 2 images")
    hashes = []
    for f in files:
        im = load_rgba(f)
        h_variants = [(lbl, dhash64(v)) for lbl, v in dihedral_variants(im, Transpose)]
        hashes.append((f, im.size, h_variants))

    findings = []
    pairs_checked = 0
    for i in range(len(hashes)):
        p1, sz1, hv1 = hashes[i]
        for j in range(i + 1, len(hashes)):
            p2, sz2, hv2 = hashes[j]
            pairs_checked += 1
            target_h = hv2[0][1]
            best_lbl, best_dist = min(((lbl, hamming(h, target_h)) for lbl, h in hv1), key=lambda x: x[1])
            if best_dist <= args.max_distance:
                findings.append({
                    "image_a": p1.name,
                    "image_b": p2.name,
                    "size_a": list(sz1),
                    "size_b": list(sz2),
                    "best_transform": best_lbl,
                    "dhash_hamming_distance": best_dist,
                })
    findings.sort(key=lambda x: x["dhash_hamming_distance"])
    return {
        "institution": "Elisabeth Bik / ORI / EMBO",
        "check": "near-dups",
        "images_checked": len(files),
        "pairs_checked": pairs_checked,
        "max_distance": args.max_distance,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Perceptual hash similarity prioritizes visual review only; shared controls, low-detail backgrounds, or multi-channel captures of the same FOV can score close.",
        ],
        "next_step": "Visually inspect flagged pairs side-by-side against uncropped original acquisitions and figure captions.",
    }


def cmd_contrast_enhance(args) -> dict:
    _, ImageOps, _ = require_pillow()
    src = args.image
    if not src.is_file():
        raise ValueError(f"image not found: {src}")
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    im = load_rgba(src).convert("RGB")

    auto_path = out_dir / f"{src.stem}_autocontrast.png"
    ImageOps.autocontrast(im, cutoff=1).save(auto_path)

    # Gamma boost (gamma = 0.45) to highlight faint background splice boundaries
    lut = [min(255, int(round(((i / 255.0) ** 0.45) * 255.0))) for i in range(256)] * 3
    gamma_path = out_dir / f"{src.stem}_gamma_boost.png"
    im.point(lut).save(gamma_path)

    return {
        "institution": "ORI / EMBO Data Integrity",
        "check": "contrast-enhance",
        "source": src.name,
        "outputs": [str(auto_path), str(gamma_path)],
        "flagged": 0,
        "benign_explanations": [
            "JPEG compression blocks and disclosed lane rearrangements can produce visible edges under high contrast.",
        ],
        "next_step": "Inspect enhanced copies for undisclosed lane splices or erased background patches, and verify against lossless raw files.",
    }


def format_text(res: dict) -> str:
    lines = [f"[{res['institution']} / {res['check']}] flagged={res['flagged']}"]
    if res["check"] == "exact-dups":
        lines[0] += f" images={res['images_checked']} pairs={res['pairs_checked']}"
        for f in res["findings"]:
            lines.append(f"  - {f['image_a']} == {f['image_b']} via {', '.join(f['matched_transforms'])}")
    elif res["check"] == "near-dups":
        lines[0] += f" images={res['images_checked']} pairs={res['pairs_checked']} max_dist={res['max_distance']}"
        for f in res["findings"]:
            lines.append(
                f"  - {f['image_a']} ~ {f['image_b']} (transform={f['best_transform']}, dHash dist={f['dhash_hamming_distance']})"
            )
    elif res["check"] == "contrast-enhance":
        lines.append(f"  wrote preview copies: {', '.join(res['outputs'])}")
    lines.append(f"  Next step: {res['next_step']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Elisabeth Bik / ORI / EMBO image integrity screening (offline, read-only).")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("exact-dups", help="Check image pairs or folder for exact pixel matches across 8 orientations")
    p.add_argument("paths", nargs="+", type=Path)
    p.set_defaults(func=cmd_exact_dups)

    p = sub.add_parser("near-dups", help="Screen image pairs or folder via 64-bit dHash across 8 orientations")
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--max-distance", type=int, default=6, help="Max Hamming distance out of 64 (default 6)")
    p.set_defaults(func=cmd_near_dups)

    p = sub.add_parser("contrast-enhance", help="Generate read-only contrast-enhanced copies to inspect splice seams")
    p.add_argument("image", type=Path)
    p.add_argument("out_dir", type=Path)
    p.set_defaults(func=cmd_contrast_enhance)

    args = parser.parse_args(argv)
    try:
        res = args.func(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_text(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
