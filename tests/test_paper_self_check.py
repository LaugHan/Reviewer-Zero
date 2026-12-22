"""Run from the repository root with python3 -m unittest discover -s tests."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "paper-self-check"
EXAMPLE = SKILL / "assets" / "example.csv"


class Checks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def check(self, *args, error=False):
        proc = subprocess.run(
            [sys.executable, "-B", str(SKILL / "scripts" / "check.py"), *map(str, args)],
            cwd=self.folder, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 2 if error else 0, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        if error:
            self.assertFalse(proc.stdout)
        return proc.stderr if error else proc.stdout

    def csv(self, text, name="data.csv"):
        path = self.folder / name
        path.write_text(text, encoding="utf-8-sig")
        return path

    def test_example(self):
        output = self.check("offset", EXAMPLE, "A", "B")
        self.assertIn("2–5 行，连续 4 行差值为 0.30", output)
        output = self.check("mean", EXAMPLE, "avg", "run1", "run2", "run3")
        self.assertIn("第 4 行，报告 7，复算 24/3", output)

    def test_exact_offsets_and_breaks(self):
        path = self.csv("A,B\n0.45,0.15\n0.6,0.3\n,2\n1e0,0.70\n2,1.70\n4,9\n")
        original = path.read_bytes()
        out = self.check("offset", path, "B", "A", "--min-run", 2)
        self.assertIn("2–3 行，连续 2 行差值为 -0.30", out)
        self.assertIn("5–6 行，连续 2 行差值为 -0.30", out)
        self.assertNotIn("连续 4 行", out)
        self.assertEqual(original, path.read_bytes())

    def test_blank_rows_break_runs(self):
        path = self.csv("A,B\n1,1\n2,2\n\n3,3\n4,4\n")
        out = self.check("offset", path, "A", "B")
        self.assertNotIn("差值为", out)
        self.assertIn("有 0 段", out)

    def test_keyed_comparison_keeps_leading_zeros(self):
        old = self.csv("id,score\n01,2\n1,7\n2,3\nx,\n")
        new = self.csv("score,id\n7,1\n1,01\n4,3\n8,x\n", "new.csv")
        out = self.check("compare", old, new, "id", "score")
        self.assertIn("可比 2 条，变化 1 条，缺值 1 条，单侧记录 2 条", out)
        self.assertIn("旧版第 2 行 → 新版第 3 行", out)
        self.assertIn("变化 -1", out)

    def test_comparison_does_not_echo_identifiers_or_invalid_values(self):
        old = self.csv("id,score\ncase-A,5\ncase-B,2\ncase-C,\n")
        new = self.csv("id,score\ncase-A,7\ncase-D,1\ncase-C,3\n", "new.csv")
        output = self.check("compare", old, new, "id", "score")
        self.assertNotIn("case-", output)
        self.assertIn("仅在旧版第 3 行", output)
        self.assertIn("仅在新版第 3 行", output)
        self.assertIn("旧版第 4 行 → 新版第 4 行 数值缺失", output)
        bad = self.csv("id,score\ncase-A,sensitive-text\n", "bad.csv")
        error = self.check("compare", old, bad, "id", "score", error=True)
        self.assertIn("第 2 行 score 列", error)
        self.assertNotIn("sensitive-text", error)
        self.assertNotIn("case-A", error)

    def test_bad_tables_stop_without_partial_findings(self):
        for text in ("A,A\n1,2\n", "A,B\n1\n", "A,B\n1,NaN\n", "A,B\n1,\n",
                     "A,B\n1,2\n2,3\n3,4\n4,infinity\n", "A,B\n1,1%\n"):
            with self.subTest(text=text):
                self.check("offset", self.csv(text), "A", "B", error=True)
        repeated = self.csv("id,score\n1,2\n1,3\n")
        self.check("compare", repeated, repeated, "id", "score", error=True)
        self.check("mean", EXAMPLE, "avg", "run1", "run1", error=True)

    def test_mean_rounding_boundary_and_missing(self):
        path = self.csv("avg,x,y\n1.00,1.01,1\n1.00,1.011,1\n2,,2\n")
        result = self.check("mean", path, "avg", "x", "y", "--tolerance", ".005")
        self.assertNotIn("第 2 行", result)
        self.assertIn("第 3 行", result)
        self.assertIn("第 4 行缺值", result)
        self.check("mean", path, "avg", "x", "y", "--tolerance", "-1", error=True)

    def test_integer_scores_use_display_precision(self):
        self.assertIn("无可行", self.check("grim", 3, "2.50"))
        self.assertIn("总分为 7", self.check("grim", 3, "2.33"))
        self.assertIn("总分为 7", self.check("grim", 3, "2.3"))
        self.assertIn("无可行", self.check("grim", 3, "2.30"))
        self.assertIn("总分为 1", self.check("grim", 8, "0.12"))
        self.check("grim", 0, "2.50", error=True)

    @unittest.skipUnless(Image is not None and hasattr(Image, "Transpose"), "Pillow >= 9.1")
    def test_rotated_image_and_pixel_change(self):
        a, b = self.folder / "a.png", self.folder / "b.png"
        source = Image.new("RGB", (3, 2))
        source.putdata([(i, 7, 11) for i in range(6)])
        source.save(a)
        rotated = source.transpose(Image.Transpose.ROTATE_90)
        rotated.save(b)
        self.assertIn("逆时针 90°", self.check("image", a, b))
        rotated.putpixel((0, 0), (99, 7, 11))
        rotated.save(b)
        self.assertIn("未发现", self.check("image", a, b))


class Catalogue(unittest.TestCase):
    def test_counts_match_the_linked_guides(self):
        index = (ROOT / "METHODS.md").read_text(encoding="utf-8")
        guides = re.findall(r"^\| \[.*?\]\((skills/[^)]+\.md)\) \| (\d+) \|", index, re.M)
        self.assertTrue(guides)
        all_ids = []
        for guide, count in guides:
            body = (ROOT / guide).read_text(encoding="utf-8")
            ids = re.findall(r'<a name="m(\d+)"></a>', body)
            self.assertEqual(len(ids), int(count))
            self.assertEqual(ids, re.findall(r"^## (\d+)", body, re.M))
            for section in body.split('<a name="m')[1:]:
                for field in ("需要", "检查", "记录", "复核", "依据"):
                    self.assertIn(f"**{field}**", section)
                self.assertIn("https://", section)
            all_ids.extend(ids)
        self.assertEqual(len(set(all_ids)), len(all_ids))
        self.assertIn(f"{len(all_ids)} 种方法", index)


if __name__ == "__main__":
    unittest.main()
