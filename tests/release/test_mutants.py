"""Stage 1a: mutants, their engine verdicts and rule traceability (no Java needed).

The engine verdicts are stored in tests/mutants/engine_verdicts.tsv; the engine
CI job (stage 1b) recomputes them and fails on any difference.
"""
import csv
import filecmp
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MUTANTS = REPO_ROOT / "tests" / "mutants"
REFERENCE = REPO_ROOT / "references" / "camunda-knowledge-snapshot.md"
VERDICTS = ("rejected_at_deploy", "failed_at_run", "accepted")


def read_tsv(path):
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    return list(csv.DictReader(lines, delimiter="\t"))


def engine_verdict(row):
    if row["deploy"] == "DEPLOY_FAIL":
        return "rejected_at_deploy"
    if row["run"] == "RUN_FAIL":
        return "failed_at_run"
    return "accepted"


class MutantTests(unittest.TestCase):
    def setUp(self):
        self.expected = {r["file"]: r for r in read_tsv(MUTANTS / "expected.tsv")}
        self.engine = {r["file"]: r for r in read_tsv(MUTANTS / "engine_verdicts.tsv")}
        self.files = sorted(p.name for p in MUTANTS.glob("[em]_*.bpmn"))

    def test_every_mutant_is_listed(self):
        self.assertGreaterEqual(len(self.files), 32)
        self.assertEqual(sorted(self.expected), self.files)
        self.assertEqual(sorted(f for f in self.engine if not f.startswith("base_")), self.files)

    def test_base_diagram_is_accepted(self):
        base = self.engine["base_good1_collab.bpmn"]
        self.assertEqual((base["deploy"], base["run"]), ("DEPLOY_OK", "RUN_OK"))

    def test_engine_verdicts_match_expected(self):
        for name, exp in self.expected.items():
            self.assertIn(exp["expected"], VERDICTS, name)
            got = self.engine[name]
            self.assertEqual(engine_verdict(got), exp["expected"], name)
            self.assertIn(exp["error_fragment"], got["message"], name)

    def test_history_ttl_mutant_proves_enforcement_is_on(self):
        row = self.engine["e_no_historyTimeToLive.bpmn"]
        self.assertEqual(row["deploy"], "DEPLOY_FAIL")
        self.assertIn("ENGINE-12018", row["message"])

    def test_original_set_rejection_count(self):
        new = {
            "e_initiator_without_declaration.bpmn", "e_empty_subprocess.bpmn", "e_child_order_inside_node.bpmn",
            "e_single_xor_branch_with_condition.bpmn", "e_juel_reserved_word.bpmn",
            "e_historyTimeToLive_bad_format.bpmn", "e_empty_variableMappingClass.bpmn",
            "e_collapsed_subprocess_without_plane.bpmn",
        }
        original = [n for n in self.files if n not in new]
        self.assertEqual(len(original), 24)
        rejected = [n for n in original if self.expected[n]["expected"] != "accepted"]
        self.assertEqual(len(rejected), 16)

    def test_generator_reproduces_mutants(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "-I", str(MUTANTS / "make_mutants.py"), tmp], check=True)
            produced = sorted(p.name for p in Path(tmp).glob("*.bpmn"))
            self.assertEqual(produced, self.files)
            for name in produced:
                self.assertTrue(filecmp.cmp(Path(tmp) / name, MUTANTS / name, shallow=False), name)


class TraceabilityTests(unittest.TestCase):
    """Т1.6 without the engine: every engine mark points to a rejected mutant."""

    def setUp(self):
        self.rows = read_tsv(REPO_ROOT / "tests" / "traceability.tsv")
        self.expected = {r["file"]: r for r in read_tsv(MUTANTS / "expected.tsv")}

    def test_rows_point_to_existing_mutants_with_matching_verdicts(self):
        for row in self.rows:
            self.assertTrue((MUTANTS / row["mutant"]).is_file(), row["mutant"])
            self.assertEqual(row["engine_verdict"], self.expected[row["mutant"]]["expected"], row["mutant"])

    def test_every_engine_mark_is_traced_and_rejected(self):
        traced = {row["mutant"]: row for row in self.rows}
        marks = [l for l in REFERENCE.read_text(encoding="utf-8").splitlines() if l.startswith("> проверено движком:")]
        self.assertGreaterEqual(len(marks), 7)
        for line in marks:
            names = re.findall(r"`([em]_[A-Za-z_]+)`", line)
            self.assertTrue(names, f"engine mark without a mutant: {line}")
            for name in names:
                file = name + ".bpmn"
                self.assertIn(file, traced, f"{file} not in tests/traceability.tsv")
                self.assertNotEqual(traced[file]["engine_verdict"], "accepted", file)


if __name__ == "__main__":
    unittest.main()
