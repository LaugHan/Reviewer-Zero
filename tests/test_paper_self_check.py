"""Run from the repository root with: python3 -m unittest discover -s tests"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

try:
    import numpy as np
except ImportError:
    np = None

try:
    from scipy import stats as scipy_stats
except ImportError:
    scipy_stats = None

try:
    from PIL import Image
except ImportError:
    Image = None


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
MASTER_EXAMPLE = SKILLS / "paper-self-check" / "assets" / "example.csv"
SRI_EXAMPLE = SKILLS / "eth-sri" / "assets" / "example_curves.csv"


def run_script(script: Path, *args, cwd: Path, expect_error: bool = False) -> str:
    proc = subprocess.run(
        [sys.executable, "-B", str(script), *map(str, args)],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
    )
    if expect_error:
        if proc.returncode != 2:
            raise AssertionError(f"Expected exit code 2, got {proc.returncode}: stdout={proc.stdout} stderr={proc.stderr}")
        if "Traceback" in proc.stderr:
            raise AssertionError(f"Unexpected traceback: {proc.stderr}")
        return proc.stderr
    if proc.returncode != 0:
        raise AssertionError(f"Command failed ({proc.returncode}): {proc.stderr}")
    if "Traceback" in proc.stderr:
        raise AssertionError(f"Unexpected traceback: {proc.stderr}")
    return proc.stdout


def write_minimal_xlsx(path: Path, sheet_xml: str, shared_strings: list[str] | None = None, calc_chain: bool = True) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
        if shared_strings is not None:
            si_xml = "".join(f"<si><t>{s}</t></si>" for s in shared_strings)
            zf.writestr(
                "xl/sharedStrings.xml",
                f'<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">{si_xml}</sst>',
            )
        if calc_chain:
            zf.writestr(
                "xl/calcChain.xml",
                '<?xml version="1.0" encoding="UTF-8"?><calcChain xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><c r="C2" i="1"/></calcChain>',
            )
    return path


class InstitutionalChecks(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.folder = Path(self._tmp.name)

    def write_file(self, name: str, content: str) -> Path:
        p = self.folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return p

    # --- 1. ETH Zurich SRI Lab ---

    @unittest.skipUnless(np is not None, "numpy required for default_rng test")
    def test_eth_sri_prng_offset_example(self):
        script = SKILLS / "eth-sri" / "scripts" / "check.py"
        out = run_script(
            script, "--json", "prng-scan", SRI_EXAMPLE,
            "--col", "fine_seed7", "--ref-col", "bold", "--mode", "offset", "--seeds", "0-10",
            cwd=self.folder,
        )
        res = json.loads(out)
        self.assertEqual(res["flagged"], 1)
        f = res["findings"][0]
        self.assertEqual(f["family"], "np_default_rng_normal")
        self.assertEqual(f["seed"], 7)
        self.assertGreater(f["abs_r"], 0.9999)
        self.assertLess(f["control_abs_r"], 0.6)

    def test_eth_sri_prng_stdlib_diff2(self):
        rng = random.Random(13)
        noise = [rng.gauss(0.0, 1.0) for _ in range(25)]
        # Linear trend disappears under 2nd finite difference
        rows = ["step,y"] + [f"{i},{10.0 + 0.5 * i + 2.0 * noise[i]:.8f}" for i in range(25)]
        p = self.write_file("trend.csv", "\n".join(rows) + "\n")
        script = SKILLS / "eth-sri" / "scripts" / "check.py"
        res = json.loads(
            run_script(script, "--json", "prng-scan", p, "--col", "y", "--mode", "diff2", "--seeds", "10-15", cwd=self.folder)
        )
        self.assertEqual(res["flagged"], 1)
        self.assertEqual(res["findings"][0]["family"], "python_random_gauss")
        self.assertEqual(res["findings"][0]["seed"], 13)

    def test_eth_sri_table_mean_and_baseline_redaction(self):
        script = SKILLS / "eth-sri" / "scripts" / "check.py"
        p = self.write_file("t.csv", "avg,r1,r2,r3\n7.0,7,8,9\n6.5,7,8,9\n8.00,8.01,7.99,8.00\n")
        res = json.loads(run_script(script, "--json", "table-mean", p, "avg", "r1", "r2", "r3", "--tolerance", "0.005", cwd=self.folder))
        self.assertEqual(res["flagged"], 2)
        self.assertTrue(res["findings"][1]["outside_run_range"])

        old = self.write_file("old.csv", "id,score\n01,2\ncase-A,5\ncase-B,2\n")
        new = self.write_file("new.csv", "score,id\n1,01\n7,case-A\n9,case-D\n")
        out = run_script(script, "--json", "baseline-diff", old, new, "id", "score", cwd=self.folder)
        self.assertNotIn("case-", out)
        res_b = json.loads(out)
        self.assertEqual(res_b["comparable"], 2)
        self.assertEqual(res_b["changed"], 2)

        bad = self.write_file("bad.csv", "id,score\ncase-A,secret-text\n")
        err = run_script(script, "baseline-diff", old, bad, "id", "score", cwd=self.folder, expect_error=True)
        self.assertNotIn("secret-text", err)
        self.assertNotIn("case-A", err)

    def test_eth_sri_curve_scale(self):
        rows = ["a,b,c"] + [f"{i},{2.5 * i - 10.0},{(i * 7) % 11}" for i in range(15)]
        p = self.write_file("curves.csv", "\n".join(rows) + "\n")
        script = SKILLS / "eth-sri" / "scripts" / "check.py"
        res = json.loads(run_script(script, "--json", "curve-scale", p, cwd=self.folder))
        self.assertEqual(res["flagged"], 1)
        self.assertEqual(res["findings"][0]["col_a"], "a")
        self.assertEqual(res["findings"][0]["col_b"], "b")

    # --- 2. Data Colada ---

    def test_data_colada_xlsx_audit(self):
        sheet_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
          <sheetData>
            <row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="s"><v>1</v></c></row>
            <row r="2"><c r="A2" t="s"><v>2</v></c><c r="C2"><f>A2+B2</f><v>10</v></c></row>
            <row r="3"><c r="A3" t="s"><v>3</v></c><c r="C3"><f>A3+B3</f><v>20</v></c></row>
            <row r="4"><c r="A4" t="s"><v>4</v></c><c r="C4"><f>A4+B4</f><v>30</v></c></row>
            <row r="5"><c r="A5" t="s"><v>5</v></c><c r="C5"><v>999</v></c></row>
            <row r="6"><c r="A6" t="s"><v>6</v></c><c r="C6"><f>A6+B5</f><v>40</v></c></row>
          </sheetData>
        </worksheet>"""
        xlsx = write_minimal_xlsx(
            self.folder / "test.xlsx",
            sheet_xml,
            shared_strings=["gene", "total", "TP53", "BRCA1", "1-Mar", "EGFR", "MYC"],
            calc_chain=True,
        )
        script = SKILLS / "data-colada" / "scripts" / "check.py"
        res = json.loads(run_script(script, "--json", "xlsx-audit", xlsx, cwd=self.folder))
        self.assertTrue(res["has_calc_chain"])
        types = {(f["cell"], f["type"]) for f in res["findings"]}
        self.assertIn(("C5", "hardcoded_constant_in_formula_column"), types)
        self.assertIn(("C6", "formula_pattern_break"), types)
        self.assertIn(("A4", "possible_date_coerced_text"), types)

    def test_data_colada_offset_terminal_and_clustering(self):
        script = SKILLS / "data-colada" / "scripts" / "check.py"
        p = self.write_file("off.csv", "A,B\n0.45,0.15\n0.6,0.3\n\n1.0,0.7\n2.0,1.7\n3.0,2.7\n")
        res = json.loads(run_script(script, "--json", "offset-runs", p, "A", "B", "--min-run", "3", cwd=self.folder))
        self.assertEqual(res["flagged"], 1)
        self.assertEqual(res["findings"][0]["start_row"], 5)
        self.assertEqual(res["findings"][0]["end_row"], 7)

        td = self.write_file(
            "odo.csv",
            "wave,miles\n"
            + "".join(f"w1,{1000 * (i + 1)}\n" for i in range(12))
            + "".join(f"w2,{1037 + 13 * i}\n" for i in range(12)),
        )
        res_td = json.loads(run_script(script, "--json", "terminal-digits", td, "miles", "--group", "wave", cwd=self.folder))
        self.assertEqual(res_td["flagged"], 1)

        vc = self.write_file(
            "dup.csv",
            "v\n" + "\n".join(["12.34", "12.34", "12.34", "12.34", "15.67", "15.67", "15.67", "18.91", "18.91", "21.05"]) + "\n",
        )
        res_vc = json.loads(run_script(script, "--json", "value-clustering", vc, "v", "--permutations", "200", cwd=self.folder))
        self.assertEqual(res_vc["flagged"], 1)

    # --- 3. scrutiny / GRIM / GRIMMER / DEBIT ---

    def test_scrutiny_grim_grimmer_debit(self):
        script = SKILLS / "scrutiny-grim" / "scripts" / "check.py"
        self.assertFalse(json.loads(run_script(script, "--json", "grim", "3", "2.50", cwd=self.folder))["consistent"])
        self.assertTrue(json.loads(run_script(script, "--json", "grim", "3", "2.33", cwd=self.folder))["consistent"])

        # True integer sample [1, 2, 3, 4, 5]: n=5, mean=3.00, sample sd=1.5811... -> 1.58
        self.assertTrue(json.loads(run_script(script, "--json", "grimmer", "5", "3.00", "1.58", cwd=self.folder))["consistent"])
        # Impossible SD for n=5, mean=3.00 (sum=15 odd -> sum_sq must be odd, min sum_sq = 45; sd=0.10 -> ss≈45.04 impossible)
        self.assertFalse(json.loads(run_script(script, "--json", "grimmer", "5", "3.00", "0.10", cwd=self.folder))["consistent"])

        # Binary n=20, k=9 -> mean=0.45, sample sd = sqrt(9*11/(20*19)) = 0.5104 -> 0.51
        self.assertTrue(json.loads(run_script(script, "--json", "debit", "20", "0.45", "0.51", cwd=self.folder))["consistent"])
        self.assertFalse(json.loads(run_script(script, "--json", "debit", "20", "0.45", "0.20", cwd=self.folder))["consistent"])

    # --- 4. statcheck ---

    @unittest.skipUnless(scipy_stats is not None, "scipy required for cross-validation")
    def test_statcheck_math_matches_scipy(self):
        spec = importlib.util.spec_from_file_location("statcheck_mod", SKILLS / "statcheck" / "scripts" / "check.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertAlmostEqual(mod.p_t_two_tailed(2.45, 28), float(2 * scipy_stats.t.sf(2.45, 28)), places=8)
        self.assertAlmostEqual(mod.p_f(3.85, 2, 45), float(scipy_stats.f.sf(3.85, 2, 45)), places=8)
        self.assertAlmostEqual(mod.p_chi2(9.21, 2), float(scipy_stats.chi2.sf(9.21, 2)), places=8)
        self.assertAlmostEqual(mod.p_z_two_tailed(1.96), float(2 * scipy_stats.norm.sf(1.96)), places=8)

    def test_statcheck_scan(self):
        script = SKILLS / "statcheck" / "scripts" / "check.py"
        txt = self.write_file(
            "paper.txt",
            "Group A differed significantly, t(28) = 2.45, p = .021.\n"
            "Incorrect decision error: t(28) = 1.45, p = .020.\n"
            "One-tailed match: t(28) = 1.70, p = .050.\n"
            "Bad ANOVA: F(2, 45) = 1.10, p < .01.\n",
        )
        res = json.loads(run_script(script, "--json", "scan", txt, cwd=self.folder))
        self.assertEqual(res["tests_detected"], 4)
        self.assertEqual(res["flagged"], 3)
        self.assertGreaterEqual(res["decision_errors"], 2)
        one_tail = [f for f in res["findings"] if f["stat"] == "1.70"][0]
        self.assertTrue(one_tail["consistent_if_one_tailed"])

    # --- 5. Elisabeth Bik / ORI ---

    @unittest.skipUnless(Image is not None and hasattr(Image, "Transpose"), "Pillow >= 9.1 required")
    def test_bik_ori_exact_near_and_enhance(self):
        script = SKILLS / "bik-ori" / "scripts" / "check.py"
        img_dir = self.folder / "figs"
        img_dir.mkdir()
        a = Image.new("RGB", (32, 24))
        a.putdata([((x * 17 + y * 9) % 256, (x * 5 + y * 13) % 256, (x * 23) % 256) for y in range(24) for x in range(32)])
        p1, p2, p3 = img_dir / "a.png", img_dir / "b_rot.png", img_dir / "c_diff.png"
        a.save(p1)
        a.transpose(Image.Transpose.ROTATE_90).save(p2)
        c = Image.new("RGB", (32, 24))
        c.putdata([((x * 3) % 256, (y * 11) % 256, ((x ^ y) * 19) % 256) for y in range(24) for x in range(32)])
        c.save(p3)

        ex = json.loads(run_script(script, "--json", "exact-dups", img_dir, cwd=self.folder))
        self.assertEqual(ex["flagged"], 1)
        self.assertIn("rotate_90_ccw", ex["findings"][0]["matched_transforms"])

        nd = json.loads(run_script(script, "--json", "near-dups", img_dir, cwd=self.folder))
        self.assertGreaterEqual(nd["flagged"], 1)

        out_dir = self.folder / "previews"
        en = json.loads(run_script(script, "--json", "contrast-enhance", p1, out_dir, cwd=self.folder))
        self.assertEqual(len(en["outputs"]), 2)
        for out_p in en["outputs"]:
            self.assertTrue(Path(out_p).is_file())

    # --- 6. BMJ INSPECT-SR ---

    def test_inspect_sr_flow_constraints_and_runs(self):
        script = SKILLS / "inspect-sr" / "scripts" / "check.py"
        flow = self.write_file(
            "flow.json",
            json.dumps({
                "enrolled": 100,
                "excluded_before_allocation": 10,
                "arms": [
                    {"name": "treatment", "allocated": 45, "lost": 3, "excluded_analysis": 2, "analyzed": 40},
                    {"name": "control", "allocated": 45, "lost": 2, "excluded_analysis": 0, "analyzed": 41},
                ],
            }),
        )
        res_f = json.loads(run_script(script, "--json", "flow-check", flow, cwd=self.folder))
        self.assertEqual(res_f["flagged"], 1)
        self.assertEqual(res_f["findings"][0]["stage"], "arm:control")

        ipd = self.write_file(
            "ipd.csv",
            "pid,age,start,end,arm\n"
            "P001,25,2026-01-01,2026-02-01,A\n"
            "P002,15,2026-03-01,2026-02-01,A\n",
        )
        out_c = run_script(
            script, "--json", "constraint-check", ipd,
            "--rule", "age>=18", "--date-order", "start<=end",
            cwd=self.folder,
        )
        self.assertNotIn("P002", out_c)
        self.assertEqual(json.loads(out_c)["flagged"], 2)

        runs_csv = self.write_file("runs.csv", "arm\n" + "A\n" * 10 + "B\n" * 10)
        res_r = json.loads(run_script(script, "--json", "runs-test", runs_csv, "arm", cwd=self.folder))
        self.assertEqual(res_r["flagged"], 1)
        self.assertEqual(res_r["observed_runs"], 2)

    # --- 7. PPS & Crossref ---

    def test_pps_crossref_offline_checks(self):
        script = SKILLS / "pps-crossref" / "scripts" / "check.py"
        tex = self.write_file(
            "draft.tex",
            "We train a profound neural network using irregular timberland features.\n"
            "As shown in \\ref{fig:main} and \\ref{fig:missing}.\n"
            "\\label{fig:main}\n"
            "\\label{tab:orphan}\n",
        )
        tp = json.loads(run_script(script, "--json", "tortured-phrases", tex, cwd=self.folder))
        self.assertEqual(tp["flagged"], 2)
        ra = json.loads(run_script(script, "--json", "ref-audit", tex, cwd=self.folder))
        self.assertEqual(ra["flagged"], 2)
        # Offline guard: doi-check must refuse without --online
        run_script(script, "doi-check", tex, cwd=self.folder, expect_error=True)

    # --- 8. Unified Orchestrator & Wrapper ---

    def test_unified_scanner_end_to_end(self):
        paper_dir = self.folder / "my_paper"
        paper_dir.mkdir()
        (paper_dir / "paper.tex").write_text(
            "Our counterfeit consciousness model achieved t(20) = 1.10, p = .010.\n"
            "See \\ref{fig:ghost}.\n",
            encoding="utf-8",
        )
        (paper_dir / "table.csv").write_text(MASTER_EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")

        scan_script = SKILLS / "paper-self-check" / "scripts" / "scan.py"
        res = json.loads(run_script(scan_script, "--json", paper_dir, cwd=self.folder))
        self.assertFalse(res["online"])
        self.assertGreaterEqual(res["total_flagged"], 4)
        skills_seen = {row["skill"] for row in res["coverage"]}
        self.assertTrue({"eth-sri", "data-colada", "statcheck", "pps-crossref", "scrutiny-grim", "inspect-sr", "bik-ori"}.issubset(skills_seen))

        # Verify Markdown report strictly adheres to REPORT_TEMPLATE.md sections
        md_out = run_script(scan_script, paper_dir, cwd=self.folder)
        for heading in (
            "## 1. Audit Metadata",
            "## 2. Executive Summary",
            "## 3. Institutional Method Coverage",
            "## 4. Flagged Observations for Verification",
            "### [F-01]",
            "## 5. Agent & Manual Verification Notes",
            "## 6. Reproducibility & Privacy Statement",
        ):
            self.assertIn(heading, md_out)

        # Hidden parent directory must not cause scan.py to skip target files
        hidden_parent = self.folder / ".hidden_parent" / "paper_dir"
        hidden_parent.mkdir(parents=True)
        (hidden_parent / "draft.txt").write_text("We use counterfeit consciousness.\n", encoding="utf-8")
        res_h = json.loads(run_script(scan_script, "--json", hidden_parent / "draft.txt", cwd=self.folder))
        self.assertEqual(res_h["inventory"]["text"], 1)
        self.assertGreaterEqual(res_h["total_flagged"], 1)

        # Backward-compatible convenience CLI wrapper
        wrapper = SKILLS / "paper-self-check" / "scripts" / "check.py"
        out = run_script(wrapper, "--json", "offset", MASTER_EXAMPLE, "A", "B", cwd=self.folder)
        self.assertEqual(json.loads(out)["flagged"], 1)


class Catalogue(unittest.TestCase):
    def test_institutional_packs_match_methods_index(self):
        methods_md = (ROOT / "METHODS.md").read_text(encoding="utf-8")
        packs = re.findall(r"\[`([a-z0-9-]+)`\]\(skills/([a-z0-9-]+)/SKILL\.md\)", methods_md)
        self.assertGreaterEqual(len(packs), 7)
        for label, folder in packs:
            self.assertEqual(label, folder)
            pack_dir = SKILLS / folder
            skill_md = (pack_dir / "SKILL.md").read_text(encoding="utf-8")
            sources_md = (pack_dir / "sources.md").read_text(encoding="utf-8")
            check_py = pack_dir / "scripts" / "check.py"
            self.assertTrue(skill_md.startswith("---\nname: " + folder))
            self.assertIn("https://", sources_md)
            self.assertIn("## Reproduction Scope", sources_md)
            self.assertIn("## Benign Explanations", sources_md)
            self.assertTrue(check_py.is_file(), f"Missing {check_py}")
            # Every script must respond cleanly to --help
            proc = subprocess.run([sys.executable, "-B", str(check_py), "--help"], capture_output=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_github_contribution_templates_exist(self):
        for rel in (
            "AGENTS.md",
            "CLAUDE.md",
            "REPORT_TEMPLATE.md",
            ".github/ISSUE_TEMPLATE/submit-method.yml",
            ".github/ISSUE_TEMPLATE/submit-case.yml",
            ".github/PULL_REQUEST_TEMPLATE.md",
            "CONTRIBUTING.md",
        ):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing {rel}")
            if rel != "CLAUDE.md":
                self.assertGreater(len(p.read_text(encoding="utf-8")), 100)
        self.assertIn("@AGENTS.md", (ROOT / "CLAUDE.md").read_text(encoding="utf-8"))
        agents_text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for token in ("Mode A", "Mode B", "REPORT_TEMPLATE.md", "scripts/scan.py"):
            self.assertIn(token, agents_text)
        tpl_text = (ROOT / "REPORT_TEMPLATE.md").read_text(encoding="utf-8")
        for heading in (
            "## 1. Audit Metadata",
            "## 2. Executive Summary",
            "## 3. Institutional Method Coverage",
            "## 4. Flagged Observations for Verification",
            "## 5. Agent & Manual Verification Notes",
            "## 6. Reproducibility & Privacy Statement",
        ):
            self.assertIn(heading, tpl_text)


if __name__ == "__main__":
    unittest.main()
