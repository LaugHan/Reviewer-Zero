#!/usr/bin/env python3
"""Read-only PPS tortured-phrase, cross-reference, and opt-in Crossref DOI checks (Python 3.9+ stdlib)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request


# Curated high-precision tortured phrases documented by Cabanac, Labbe & Magazinov (PPS, arXiv:2107.06751)
TORTURED_PHRASES: dict[str, str] = {
    "counterfeit consciousness": "artificial intelligence",
    "profound neural network": "deep neural network",
    "profound learning": "deep learning",
    "irregular timberland": "random forest",
    "arbitrary woodland": "random forest",
    "irregular woodland": "random forest",
    "helped vector machine": "support vector machine",
    "bolster vector machine": "support vector machine",
    "bosom malignancy": "breast cancer",
    "bosom disease": "breast cancer",
    "flag to clamor": "signal to noise",
    "flag to commotion": "signal to noise",
    "mean squared blunder": "mean squared error",
    "mean square blunder": "mean squared error",
    "subterranean insect province": "ant colony",
    "colossal information": "big data",
    "enormous information": "big data",
    "naive bayes": "",  # intentionally excluded below if empty
    "guileless bayes": "naive Bayes",
    "gullible bayes": "naive Bayes",
    "fluffy rationale": "fuzzy logic",
    "hazy rationale": "fuzzy logic",
    "particulate swarm": "particle swarm",
    "molecule swarm": "particle swarm",
    "convolutional neural system": "convolutional neural network",
    "recurrent neural system": "recurrent neural network",
    "hereditary calculation": "genetic algorithm",
    "hereditary algorithm": "genetic algorithm",
    "vitality utilization": "energy consumption",
    "vitality usage": "energy consumption",
    "glucose intolerance": "",  # excluded
    "blood vessel hypertension": "arterial hypertension",
    "remaining neural network": "residual neural network",
    "worldwide positioning": "global positioning",
    "cloud computing": "",  # excluded
    "mist computing": "fog computing",
    "haze computing": "fog computing",
}
ACTIVE_PHRASES = {k: v for k, v in TORTURED_PHRASES.items() if v}

DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")


def read_document_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ValueError("PDF scanning requires pypdf (pip install pypdf)") from None
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return path.read_text(encoding="utf-8", errors="replace")


def cmd_tortured_phrases(args) -> dict:
    text = read_document_text(args.file)
    findings = []
    for phrase, standard in sorted(ACTIVE_PHRASES.items()):
        pat = re.compile(r"\b" + re.escape(phrase) + r"\b", re.I)
        for m in pat.finditer(text):
            line_num = text.count("\n", 0, m.start()) + 1
            findings.append({
                "line": line_num,
                "matched_phrase": m.group(0),
                "standard_term": standard,
            })
    findings.sort(key=lambda x: x["line"])
    return {
        "institution": "Problematic Paper Screener (PPS)",
        "check": "tortured-phrases",
        "file": args.file.name,
        "phrases_checked": len(ACTIVE_PHRASES),
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Non-native translation phrasing, direct quotations discussing tortured phrases, or domain-specific homonyms.",
        ],
        "next_step": "Review each flagged phrase in context against standard domain terminology and revise if unintended.",
    }


def cmd_ref_audit(args) -> dict:
    text = read_document_text(args.file)
    findings = []
    if args.file.suffix.lower() == ".tex":
        # Exact LaTeX \label{fig:...}/\label{tab:...} vs \ref{...}/\cref{...}/\autoref{...}
        labels = set(re.findall(r"\\label\{((?:fig|tab|table|figure)[^}]*)\}", text))
        refs = set()
        for grp in re.findall(r"\\(?:c|C|auto|eq|page)?ref\{([^}]*)\}", text):
            for item in grp.split(","):
                item = item.strip()
                if item.startswith(("fig", "tab", "table", "figure")):
                    refs.add(item)
        for missing in sorted(refs - labels):
            findings.append({"type": "dangling_reference", "label": missing})
        for orphan in sorted(labels - refs):
            findings.append({"type": "unreferenced_label", "label": orphan})
        defined_count = len(labels)
        referenced_count = len(refs)
    else:
        # Caption declarations vs in-text citations for Figure N / Table N
        cap_figs = set(re.findall(r"(?m)^\s*(?:Figure|Fig\.)\s+(\d+)\s*[:.]", text))
        cap_tabs = set(re.findall(r"(?m)^\s*Table\s+(\d+)\s*[:.]", text))
        ref_figs = set(re.findall(r"\b(?:Figure|Fig\.)\s+(\d+)\b", text))
        ref_tabs = set(re.findall(r"\bTable\s+(\d+)\b", text))
        # Count occurrences to distinguish caption-only mentions from body references
        for n in sorted(cap_figs, key=int):
            occ = len(re.findall(rf"\b(?:Figure|Fig\.)\s+{n}\b", text))
            if occ <= 1:
                findings.append({"type": "possible_unreferenced_figure", "label": f"Figure {n}"})
        for n in sorted(cap_tabs, key=int):
            occ = len(re.findall(rf"\bTable\s+{n}\b", text))
            if occ <= 1:
                findings.append({"type": "possible_unreferenced_table", "label": f"Table {n}"})
        if cap_figs:
            for n in sorted(ref_figs - cap_figs, key=int):
                findings.append({"type": "dangling_figure_reference", "label": f"Figure {n}"})
        if cap_tabs:
            for n in sorted(ref_tabs - cap_tabs, key=int):
                findings.append({"type": "dangling_table_reference", "label": f"Table {n}"})
        defined_count = len(cap_figs) + len(cap_tabs)
        referenced_count = len(ref_figs) + len(ref_tabs)

    return {
        "institution": "Open Science Figure-Table Audit",
        "check": "ref-audit",
        "file": args.file.name,
        "defined_count": defined_count,
        "referenced_count": referenced_count,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Merged ranges (e.g., Figures 2-4), supplementary numbering, or captions split across lines in PDF text extraction.",
        ],
        "next_step": "Click and verify every flagged cross-reference directly in the compiled PDF.",
    }


def cmd_doi_check(args) -> dict:
    if not args.online:
        raise ValueError("doi-check queries Crossref over the network and requires explicit --online opt-in")
    text = read_document_text(args.file)
    raw_dois = sorted({d.rstrip(".,;)]}") for d in DOI_RE.findall(text)})
    if args.limit > 0:
        raw_dois = raw_dois[: args.limit]
    findings = []
    checked = 0
    for doi in raw_dois:
        checked += 1
        url = f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}"
        req = urllib.request.Request(url, headers={"User-Agent": "Reviewer-Zero/0.2 (https://github.com/PeerPatch/Reviewer-Zero)"})
        try:
            with urllib.request.urlopen(req, timeout=args.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            findings.append({"doi": doi, "issue": f"http_{exc.code}"})
            continue
        except (urllib.error.URLError, TimeoutError) as exc:
            findings.append({"doi": doi, "issue": f"network_error:{exc}"})
            continue
        msg = payload.get("message", {})
        updates = msg.get("updated-by") or []
        if updates:
            labels = [u.get("label") or u.get("type") or "update" for u in updates]
            findings.append({"doi": doi, "issue": "crossmark_update_notice", "notices": labels})
        title_list = msg.get("title") or []
        title = title_list[0] if title_list else ""
        if "retracted" in title.lower():
            findings.append({"doi": doi, "issue": "retracted_in_title"})

    return {
        "institution": "Crossref / Crossmark / Retraction Watch",
        "check": "doi-check",
        "file": args.file.name,
        "dois_checked": checked,
        "flagged": len(findings),
        "findings": findings,
        "benign_explanations": [
            "Publisher errata may only adjust non-substantive metadata (e.g., funding numbers); verify the notice text on the publisher landing page.",
        ],
        "next_step": "Open the landing page for each flagged DOI to verify publication status and whether cited conclusions are affected.",
    }


def format_text(res: dict) -> str:
    lines = [f"[{res['institution']} / {res['check']}] file={res['file']} flagged={res['flagged']}"]
    for f in res["findings"]:
        if res["check"] == "tortured-phrases":
            lines.append(f"  - line {f['line']}: {f['matched_phrase']!r} (standard term: {f['standard_term']!r})")
        elif res["check"] == "ref-audit":
            lines.append(f"  - {f['type']}: {f['label']}")
        elif res["check"] == "doi-check":
            extra = f" ({', '.join(f['notices'])})" if f.get("notices") else ""
            lines.append(f"  - {f['doi']}: {f['issue']}{extra}")
    lines.append(f"  Next step: {res['next_step']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PPS tortured phrases, cross-ref audit, and opt-in Crossref DOI checks.")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("tortured-phrases", help="Offline scan for published PPS tortured phrases")
    p.add_argument("file", type=Path)
    p.set_defaults(func=cmd_tortured_phrases)

    p = sub.add_parser("ref-audit", help="Offline audit of figure/table labels and in-text cross-references")
    p.add_argument("file", type=Path)
    p.set_defaults(func=cmd_ref_audit)

    p = sub.add_parser("doi-check", help="Check public DOIs against Crossref/Crossmark (requires --online)")
    p.add_argument("file", type=Path)
    p.add_argument("--online", action="store_true", help="Explicitly allow querying api.crossref.org with public DOIs")
    p.add_argument("--limit", type=int, default=50, help="Max DOIs to query (default 50)")
    p.add_argument("--timeout", type=int, default=10, help="HTTP timeout in seconds")
    p.set_defaults(func=cmd_doi_check)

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
