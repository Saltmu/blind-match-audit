import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import Mock, patch

import calibrate as c


def output(rows):
    with redirect_stdout(io.StringIO()) as stream:
        c.report(rows, 0)
    return stream.getvalue()


class Calibration(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("cases.example.json").read_text())
        self.atom = self.data["cases"][0]["atoms"][0]
        self.atom["review"]["negative"] = dict(label="asserted", evidence="control:4-8")
        self.reply = {"answers": {self.atom["id"]: {"noul": 0.9}}}

    def test_metrics(self):
        rows = [dict(issue=1, id=str(i), side="negative", label=label, score=s,
                     status="ok", expected=c.band(s))
                for i, (label, s) in enumerate([("asserted", .4), ("asserted", .9),
                                                ("unasserted", .2), ("unasserted", .9),
                                                ("unknown", 1)])]
        result = output(rows)
        for line in ("asserted AUC 0.625", "low precision 1/1 recall 1/2",
                     "low+middle precision 1/2 recall 1/2", "high unasserted 1/2",
                     "unknown 1", "post/pre AUC N/A"):
            self.assertIn(line, result)
        self.assertEqual([c.band(x) for x in (0, .4, .9, 1)], ["low", "middle", "high", "high"])
        self.assertIn("median N/A", output([]))
        self.assertIn("recall N/A", output(rows[:1]))

    @patch("calibrate.bundle", return_value="tests")
    def test_control_and_legacy(self, bundle):
        request = Mock(return_value=self.reply)
        rows, _ = c.collect(self.data, ".", request)
        self.assertEqual(rows[0]["label"], "asserted")
        self.assertIn("asserted AUC N/A", output(rows))
        self.data["schema_version"] = 1
        del self.atom["review"]
        result = output(c.collect(self.data, ".", request)[0])
        for line in ("unknown 2", "post/pre AUC 0.500", "positive agreement 1/1 median 0.900",
                     "negative agreement 0/1", "mismatch", "high unasserted N/A"):
            self.assertIn(line, result)

    def test_validation(self):
        self.atom["review"]["negative"]["evidence"] = " "
        with self.assertRaisesRegex(ValueError, "I123-1.*negative.*evidence"):
            c.validate(self.data)

    def test_bad_answers(self):
        for value in (True, None, "0", -1, 1.01, float("nan"), float("inf")):
            self.assertEqual(c.answer({"a": {"noul": value}}, "a"), (None, "invalid"))
        with patch("calibrate.bundle", return_value="tests"):
            rows, _ = c.collect(self.data, ".", Mock(side_effect=[{}, {"answers": []}]))
        self.assertIn("unmeasured 2\nmissing 1\ninvalid 1", output(rows))

    def test_git(self):
        with tempfile.TemporaryDirectory() as repo, redirect_stderr(io.StringIO()) as log:
            def git(*args):
                subprocess.check_call(["git", "-C", repo, *args], stdout=subprocess.DEVNULL)
            git("init", "-q")
            Path(repo, "test").write_text("check")
            git("add", "test")
            git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-m", "fixture")
            self.assertIn("check", c.bundle(repo, "HEAD", ["test", "absent"]))
            case = self.data["cases"][0]
            case["positive_commit"] = "HEAD"
            request = Mock(return_value=self.reply)
            rows, _ = c.collect(self.data, repo, request)
            request.assert_called_once_with("(no test file existed)", case["atoms"])
            self.assertIn("absent HEAD", log.getvalue())
            self.assertIn("git_error 1", output(rows))
