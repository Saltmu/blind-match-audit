import copy
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).parent
    / "plugins/blind-match-audit/skills/blind-match-audit/scripts/evidence.py"
)
spec = importlib.util.spec_from_file_location("evidence", SCRIPT)
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)


class EvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.repo = Path(tmp.name)

        def git(*args):
            return subprocess.check_output(
                ["git", "-C", tmp.name, *args], text=True
            ).strip()

        git("init", "-q")
        source = cls.repo / "viewer.test"
        source.write_text(
            "zoom 125\npin\ncheck 125\nzoom 125\npin and download\ncheck 125\n"
        )
        git("add", "viewer.test")
        git(
            "-c",
            "user.name=Test",
            "-c",
            "user.email=t@example.org",
            "commit",
            "-m",
            "fixture",
        )
        cls.sha = git("rev-parse", "HEAD")
        source.write_text("changed after freezing\n")

    def setUp(self):
        def ref(line, quote):
            return dict(
                case="pin[1]",
                file="viewer.test",
                line=line,
                quote=quote,
                match="yes",
                reason="checked",
            )

        self.case = dict(
            case="pin[1]",
            file="viewer.test",
            range=[1, 3],
            setup=ref(1, "zoom 125"),
            action=dict(ref(2, "pin"), changed=["pin"]),
            assertion=ref(3, "check 125"),
        )
        self.atom = dict(
            id="A", text="Pin only", score=0.01, only_changes=["pin"], cases=[self.case]
        )
        self.data = dict(commit=self.sha, atoms=[self.atom])

    def verdict(self):
        return evidence.audit(self.repo, self.data)["atoms"][0]["verdict"]

    def test_frozen_and_ranked(self):
        self.data["atoms"].insert(0, dict(self.atom, id="high", score=0.99))
        rows = evidence.audit(self.repo, self.data)["atoms"]
        self.assertEqual(
            [(r["id"], r["verdict"]) for r in rows],
            [("A", "asserted"), ("high", "asserted")],
        )

    def test_two_changes_never_prove_one(self):
        self.atom["score"] = 1
        self.case["range"] = [4, 6]
        self.case["setup"]["line"] = 4
        self.case["action"].update(
            line=5, quote="pin and download", changed=["pin", "download"]
        )
        self.case["assertion"]["line"] = 6
        self.assertEqual(self.verdict(), "partial")
        del self.case["action"]["changed"]
        self.assertEqual(self.verdict(), "unknown")

    def test_partial_paths_do_not_combine(self):
        other = copy.deepcopy(self.case)
        other["case"] = "pin[2]"
        for role in ("setup", "action", "assertion"):
            other[role]["case"] = "pin[2]"
        del other["setup"]
        del self.case["assertion"]
        self.atom["cases"].append(other)
        self.assertEqual(self.verdict(), "partial")

    def test_contradiction_and_uncertainty(self):
        other = copy.deepcopy(self.case)
        other["assertion"]["match"] = "opposite"
        self.atom["cases"].append(other)
        self.assertEqual(self.verdict(), "contradiction")
        self.atom["cases"] = [other]
        other["setup"]["match"] = "unknown"
        self.assertEqual(self.verdict(), "unknown")

    def test_empty_search(self):
        self.atom.update(
            cases=[], reason="viewer.test searched", searched=False, score=None
        )
        self.assertEqual(self.verdict(), "unknown")
        self.atom["searched"] = True
        self.assertEqual(self.verdict(), "unasserted_candidate")

    def test_reject_bad_quotes_and_case_mixing(self):
        original = self.case["assertion"]
        for change in [
            dict(line=0),
            dict(line=6),
            dict(quote="wrong"),
            dict(case="pin[2]"),
            dict(file="other"),
            dict(line=3, quote="check 125\nzoom 125"),
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.case["assertion"] = dict(original, **change)
                self.verdict()

    def test_helper_and_commit(self):
        self.case["support"] = [
            dict(file="viewer.test", line=1, quote="zoom 125\npin", reason="helper")
        ]
        self.assertEqual(self.verdict(), "asserted")
        self.case["support"][0]["line"] = 3
        with self.assertRaises(ValueError):
            self.verdict()
        self.data["commit"] = "HEAD"
        with self.assertRaises(ValueError):
            self.verdict()
