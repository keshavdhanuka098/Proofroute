#!/usr/bin/env python3
"""Validation tests for the standalone package and the full repository.
Simulated answers are written only to temporary directories."""
import csv, hashlib, io, json, shutil, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from openpyxl import load_workbook

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "scripts"))
sys.dont_write_bytecode = True
import score_annotations as S

FULL_REPO = (P.parent / "datasets").is_dir()
NEEDS_REPO = "needs evaluation/datasets (full repository only)"

def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

KEY = read_csv(P / "coordinator" / "ITEM_KEY.csv")
CASE = {k["item_id"]: k["case_id"] for k in KEY}

def book(n):
    return P / f"reviewer_{n}" / f"reviewer_{n}_annotations.xlsx"

def table(source, tab):
    it = load_workbook(source, read_only=True)[tab].iter_rows(values_only=True)
    header = next(it)
    return [dict(zip(header, r)) for r in it]

def columns(ws):
    return {c.value: c.column for c in ws[1]}

def row_of(ws, case):
    col = columns(ws)["item_id"]
    return next(i for i in range(2, ws.max_row + 1) if CASE[ws.cell(i, col).value] == case)

def put(ws, row, **values):
    col = columns(ws)
    for name, value in values.items():
        ws.cell(row, col[name]).value = value

def simulate(n, destination, source=None):
    """A complete artificial submission; every item gets the same answer."""
    wb = load_workbook(source or book(n))
    for cell, value in (("B1", f"SIMULATED-{n}"), ("B2", "2000-01-01"), ("B3", "yes")):
        wb["START_HERE"][cell] = value
    for tab in S.TABS:
        ws = wb[tab]
        for i in range(2, ws.max_row + 1):
            if tab == "Evidence":
                put(ws, i, source_check="VERIFIED", human_label="SUPPORTED")
            else:
                put(ws, i, source_check="VERIFIED", human_label="AGREE", a_matches_passage="YES", b_matches_passage="YES")
    wb.save(destination)
    return destination

def edit(path, destination, change):
    wb = load_workbook(path)
    change(wb)
    wb.save(destination)
    return destination

def score(out, r1, r2, *extra):
    return subprocess.run([sys.executable, "-I", "-B", str(P / "scripts" / "score_annotations.py"), str(r1), str(r2),
                           "--key", str(P / "coordinator" / "ITEM_KEY.csv"),
                           "--audit", str(P / "coordinator" / "audit_priority_queue.csv"),
                           "--out", str(out), *extra], capture_output=True, text=True)

def digest():
    return {str(f.relative_to(P)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(P.rglob("*")) if f.is_file() and "__pycache__" not in f.parts}

class Package(unittest.TestCase):
    def test_coverage(self):
        for n in (1, 2):
            ids = [k["case_id"] for k in KEY if k["reviewer"] == f"reviewer_{n}"]
            self.assertEqual((len(ids), len(set(ids))), (552, 552))
            for tab, task in S.TASK.items():
                rows = table(book(n), tab)
                self.assertEqual(len(rows), 276)
                self.assertTrue(all(CASE[r["item_id"]].startswith(task) for r in rows))

    def test_sheets_blank(self):
        for n in (1, 2):
            for tab in S.TABS:
                self.assertFalse(any(r[f] for r in table(book(n), tab) for f in S.INPUTS[tab]))

    def test_zips_match_and_are_blinded(self):
        for n in (1, 2):
            name = f"reviewer_{n}_annotations.xlsx"
            with zipfile.ZipFile(P / f"reviewer_{n}_package.zip") as z:
                self.assertEqual(sorted(z.namelist()), ["REVIEWER_INSTRUCTIONS.md", name])
                packaged = io.BytesIO(z.read(name))
            for tab in S.TABS:
                rows = table(packaged, tab)
                self.assertEqual(rows, table(book(n), tab))
                for r in rows:
                    for header, value in r.items():
                        self.assertNotRegex(header, "expected|explanation|data_class|priority|case_id|upstream|assessment")
                        self.assertNotRegex(str(value or ""), r"Check-COVID_all|HealthVer/|\b(EV|CT)-\d{3}\b|\[(W\d+|D-)|label=")

    def test_independent_order(self):
        for tab in S.TABS:
            a, b = [[CASE[r["item_id"]] for r in table(book(n), tab)] for n in (1, 2)]
            self.assertNotEqual(a, b)
            self.assertEqual(set(a), set(b))

    def test_adjudication_template_pending(self):
        for tab in S.TABS:
            rows = table(P / "coordinator" / "adjudication.xlsx", tab)
            self.assertEqual({r["final_status"] for r in rows}, {"PENDING_HUMAN_REVIEW"})
            self.assertFalse(any(r["adjudicated_label"] or r["r1_label"] for r in rows))

@unittest.skipUnless(FULL_REPO, NEEDS_REPO)
class Repository(unittest.TestCase):
    def test_dataset_records_pending(self):
        for name in ("evidence_cases.jsonl", "contradiction_cases.jsonl"):
            records = [json.loads(l) for l in (P.parent / "datasets" / name).read_text(encoding="utf-8").split("\n") if l]
            self.assertEqual(len(records), 276)
            self.assertEqual({r["label_status"] for r in records}, {"PENDING_HUMAN_REVIEW"})

    def test_rebuild_reproduces_assignments(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for d in ("datasets", "sources"):
                shutil.copytree(P.parent / d, root / d)
            (root / "review_v03" / "scripts").mkdir(parents=True)
            for f in ("scripts/build_review_package.py", "REVIEWER_INSTRUCTIONS.md"):
                shutil.copy(P / f, root / "review_v03" / f)
            r = subprocess.run([sys.executable, "-I", "-B", str(root / "review_v03/scripts/build_review_package.py")],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for f in ("coordinator/ITEM_KEY.csv", "coordinator/audit_priority_queue.csv"):
                self.assertEqual((root / "review_v03" / f).read_bytes(), (P / f).read_bytes())
            for n in (1, 2):
                for tab in S.TABS:
                    self.assertEqual(table(root / "review_v03" / book(n).relative_to(P), tab), table(book(n), tab))

class Statistics(unittest.TestCase):
    def test_known_values(self):
        s = S.stats([("a","a")]*20 + [("a","b")]*5 + [("b","a")]*10 + [("b","b")]*15, ["a","b"])
        self.assertAlmostEqual(s["percent_agreement"], 0.7)
        self.assertAlmostEqual(s["cohens_kappa"], 0.4)
        self.assertAlmostEqual(s["per_label"]["a"]["specific_agreement"], 40/55)

    def test_empty_and_degenerate(self):
        self.assertIsNone(S.stats([], ["a"])["cohens_kappa"])
        self.assertIsNone(S.stats([("a","a")]*3, ["a"])["cohens_kappa"])

class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = digest()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.good = []
        for n in (1, 2):
            with zipfile.ZipFile(P / f"reviewer_{n}_package.zip") as z:
                issued = z.extract(f"reviewer_{n}_annotations.xlsx", cls.dir / f"zip{n}")
            cls.good.append(simulate(n, cls.dir / f"r{n}.xlsx", issued))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def outputs(self, r1, r2, *extra):
        out = Path(tempfile.mkdtemp(dir=self.dir))
        r = score(out, r1, r2, *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads((out / "agreement_report.json").read_text())
        return out, report, {x["case_id"]: x for x in read_csv(out / "case_comparison.csv")}

    def rejected(self, r1, r2, message):
        out = Path(tempfile.mkdtemp(dir=self.dir)) / "out"
        r = score(out, r1, r2)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("REJECTED", r.stderr)
        self.assertIn(message, r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertFalse(out.exists())

    def broken(self, message, change):
        self.rejected(edit(self.good[0], self.dir / "bad.xlsx", change), self.good[1], message)

    def test_complete_workflow(self):
        out, report, cases = self.outputs(*self.good, "--fill-adjudication", str(P / "coordinator" / "adjudication.xlsx"))
        for tab in S.TABS:
            t = report["tasks"][tab]
            self.assertEqual((t["complete"], t["incomplete"], t["source_check"]["disagreements"]), (276, 0, 0))
            rows = table(out / "adjudication_filled.xlsx", tab)
            self.assertEqual({r["final_status"] for r in rows}, {"PENDING_HUMAN_REVIEW"})
            self.assertFalse(any(r["adjudicated_label"] for r in rows))
        self.assertEqual({c["final_status"] for c in cases.values()}, {"PENDING_HUMAN_REVIEW"})
        again = score(out, *self.good, "--fill-adjudication", str(P / "coordinator" / "adjudication.xlsx"))
        self.assertIn("not overwriting", again.stderr)
        self.assertEqual(digest(), self.before)

    def test_source_check_disagreements(self):
        def change(wb):
            put(wb["Evidence"], row_of(wb["Evidence"], "EV-001"), source_check="PAGE_INACCESSIBLE")
            put(wb["Contradiction"], row_of(wb["Contradiction"], "CT-001"), source_check="LINK_WITHHELD")
            put(wb["Evidence"], row_of(wb["Evidence"], "EV-002"), source_check=None)
        out, report, cases = self.outputs(edit(self.good[0], self.dir / "src.xlsx", change), self.good[1])
        listed = {r["case_id"] for r in read_csv(out / "source_check_disagreements.csv")}
        self.assertEqual(listed, {"EV-001", "CT-001"})
        evidence = report["tasks"]["Evidence"]["source_check"]
        self.assertEqual((evidence["n"], evidence["disagreements"], evidence["incomplete"]), (275, 1, 1))
        self.assertAlmostEqual(evidence["disagreement_rate"], 1/275)
        self.assertEqual(sum(g["n"] for g in evidence["by_data_class"].values()), 275)
        self.assertEqual((cases["EV-001"]["state"], cases["EV-001"]["source_state"]), ("AGREED", "DISAGREEMENT"))

    def test_incomplete_stays_pending(self):
        def change(wb):
            ev, ct = wb["Evidence"], wb["Contradiction"]
            put(ev, row_of(ev, "EV-001"), human_label=None)
            put(ev, row_of(ev, "EV-002"), source_check=None)
            put(ct, row_of(ct, "CT-001"), human_label="Contextual disagreement")
            put(ct, row_of(ct, "CT-002"), a_matches_passage=None)
        out, report, cases = self.outputs(edit(self.good[0], self.dir / "part.xlsx", change), self.good[1],
                                          "--fill-adjudication", str(P / "coordinator" / "adjudication.xlsx"))
        for case, field in (("EV-001", "human_label"), ("EV-002", "source_check"),
                            ("CT-001", "contradiction_basis"), ("CT-002", "a_matches_passage")):
            self.assertEqual((cases[case]["state"], cases[case]["final_status"]), ("INCOMPLETE", "PENDING_HUMAN_REVIEW"))
            self.assertEqual(cases[case]["r1_missing"], field)
        self.assertEqual(report["tasks"]["Evidence"]["incomplete"], 2)
        self.assertEqual(report["tasks"]["Evidence"]["labelled_by_both"], 275)
        filled = {r["case_id"]: r for r in table(out / "adjudication_filled.xlsx", "Evidence")}
        self.assertEqual((filled["EV-001"]["state"], filled["EV-001"]["final_status"]), ("INCOMPLETE", "PENDING_HUMAN_REVIEW"))

    def test_blank_labels_are_incomplete_not_scored(self):
        paths = []
        for n in (1, 2):
            def header_only(wb, n=n):
                for cell, value in (("B1", f"SIMULATED-{n}"), ("B2", "2000-01-01"), ("B3", "yes")):
                    wb["START_HERE"][cell] = value
            paths.append(edit(book(n), self.dir / f"empty{n}.xlsx", header_only))
        _, report, cases = self.outputs(*paths)
        for tab in S.TABS:
            t = report["tasks"][tab]
            self.assertEqual((t["incomplete"], t["overall"]["percent_agreement"], t["overall"]["cohens_kappa"]), (276, None, None))
        self.assertEqual({c["state"] for c in cases.values()}, {"INCOMPLETE"})

    def test_sorted_rows_accepted(self):
        def change(wb):
            ws = wb["Evidence"]
            for r in ws.iter_rows(min_row=2):
                for c in r:
                    c.hyperlink = None
            rows = [[c.value for c in r] for r in ws.iter_rows(min_row=2)][::-1]
            for i, values in enumerate(rows, 2):
                for j, value in enumerate(values, 1):
                    ws.cell(i, j).value = value
        _, report, _ = self.outputs(edit(self.good[0], self.dir / "sorted.xlsx", change), self.good[1])
        self.assertEqual(report["tasks"]["Evidence"]["complete"], 276)

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice not installed")
    def test_libreoffice_resave_accepted(self):
        out = self.dir / "resaved"
        for path in self.good:
            subprocess.run(["soffice", f"-env:UserInstallation={(self.dir / 'profile').as_uri()}", "--headless",
                            "--convert-to", "xlsx", "--outdir", str(out), str(path)], check=True, capture_output=True, timeout=180)
        _, report, _ = self.outputs(out / "r1.xlsx", out / "r2.xlsx")
        self.assertEqual(report["tasks"]["Contradiction"]["complete"], 276)

    def test_stale_hyperlink_is_not_an_edit(self):
        def change(wb):
            ws = wb["Evidence"]
            col = columns(ws)["original_paper_url"]
            row = next(i for i in range(2, ws.max_row + 1) if not ws.cell(i, col).value)
            ws.cell(row, col).hyperlink = "https://example.org/left-behind"
            ws.cell(row, col).value = None
        path = edit(self.good[0], self.dir / "link.xlsx", change)
        with zipfile.ZipFile(path) as z:
            self.assertTrue(any(b"example.org/left-behind" in z.read(f) for f in z.namelist()))
        _, report, _ = self.outputs(path, self.good[1])
        self.assertEqual(report["tasks"]["Evidence"]["complete"], 276)

    def test_rejects_wrong_reviewer_files(self):
        self.rejected(self.good[1], self.good[0], "not assigned to this reviewer")
        self.rejected(self.good[0], self.good[0], "not assigned to this reviewer")

    def test_rejects_moved_task(self):
        def change(wb):
            a, b = wb["Evidence"], wb["Contradiction"]
            x, y = a.cell(2, 1).value, b.cell(2, 1).value
            a.cell(2, 1).value, b.cell(2, 1).value = y, x
        self.broken("not assigned to this reviewer and task", change)

    def test_rejects_missing_duplicate_and_unknown_rows(self):
        self.broken("is missing", lambda wb: wb["Evidence"].delete_rows(5))
        self.broken("duplicate item_id", lambda wb: wb["Evidence"].append([c.value for c in wb["Evidence"][2]]))
        self.broken("(blank id)", lambda wb: wb["Evidence"].cell(400, 3, "stray text"))

    def test_rejects_edited_content(self):
        self.broken("issued content was edited (claim)", lambda wb: put(wb["Evidence"], 2, claim="changed"))
        self.broken("issued content was edited (batch)", lambda wb: put(wb["Evidence"], 2, batch=99))

    def test_rejects_invalid_values(self):
        for message, tab, values in (
                ("invalid human_label", "Evidence", {"human_label": "TRUE"}),
                ("invalid source_check", "Evidence", {"source_check": "OK"}),
                ("REJECT_SOURCE needs", "Evidence", {"human_label": "REJECT_SOURCE"}),
                ("invalid a_matches_passage", "Contradiction", {"a_matches_passage": "maybe"}),
                ("invalid contradiction_basis", "Contradiction", {"contradiction_basis": "TIME"}),
                ("is not allowed with label", "Contradiction", {"contradiction_basis": "DATE"}),
                ("formulas are not accepted", "Evidence", {"human_label": '="SUPPORTED"'})):
            with self.subTest(message):
                self.broken(message, lambda wb: put(wb[tab], 2, **values))

    def test_rejects_bad_structure(self):
        self.broken("expected tabs", lambda wb: wb.create_sheet("Notes"))
        self.broken("expected tabs", lambda wb: wb.remove(wb["Evidence"]))
        self.broken("columns differ", lambda wb: wb["Evidence"].cell(1, 2, "Batch no."))
        junk = self.dir / "junk.xlsx"
        junk.write_text("not a workbook")
        self.rejected(junk, self.good[1], "not a readable")
        self.rejected(self.dir / "absent.xlsx", self.good[1], "not a readable")

    def test_rejects_bad_attestation(self):
        for cell, value, message in (("B1", None, "reviewer_name is empty"), ("B2", "tomorrow", "not a valid date"),
                                     ("B2", "2000-13-01", "not a valid date"), ("B3", "no", "not attested")):
            with self.subTest(message):
                self.broken(message, lambda wb: wb["START_HERE"].__setitem__(cell, value))
        self.broken("same reviewer", lambda wb: wb["START_HERE"].__setitem__("B1", "simulated-2"))

if __name__ == "__main__":
    unittest.main()
