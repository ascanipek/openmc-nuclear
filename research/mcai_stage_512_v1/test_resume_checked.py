"""No-transport checks of the stage's explicit resume guard."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import resume_checked


class ResumeGuardTests(unittest.TestCase):
    def setup_case(self, root, completed):
        package, group = root / "package", root / "group"
        package.mkdir()
        group.mkdir()
        manifest = {"experiments": [{"experiment_id": "E-1", "controls": {"x": 1},
                                      "calculation": {"seed": 7}}]}
        (package / "manifest.json").write_text(json.dumps(manifest))
        status = {"state": "failed", "process_alive": False,
                  "completed_experiments": ["E-1"] if completed else [],
                  "group_dir": str(group)}
        return package, group, status

    def test_no_completed_case_calls_existing_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            package, group, status = self.setup_case(Path(temp), False)
            with patch.object(sys, "argv", ["resume_checked.py", str(package)]), \
                 patch.object(resume_checked.v2_students, "verify_package",
                              return_value={"resume_checked_sha256":
                                            resume_checked.v2_students.digest(Path(resume_checked.__file__))}), \
                 patch.object(resume_checked.v2_student_runner, "status", return_value=status), \
                 patch.object(resume_checked.v2_student_runner, "resume",
                              return_value={"state": "queued"}) as mock_resume:
                resume_checked.main()
                mock_resume.assert_called_once_with(package.resolve())

    def test_missing_completed_output_blocks_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            package, group, status = self.setup_case(Path(temp), True)
            (group / "experiments/E-1/attempt_bad").mkdir(parents=True)
            with patch.object(sys, "argv", ["resume_checked.py", str(package)]), \
                 patch.object(resume_checked.v2_students, "verify_package",
                              return_value={"resume_checked_sha256":
                                            resume_checked.v2_students.digest(Path(resume_checked.__file__))}), \
                 patch.object(resume_checked.v2_student_runner, "status", return_value=status), \
                 patch.object(resume_checked.v2_student_runner, "resume") as mock_resume:
                with self.assertRaises(ValueError):
                    resume_checked.main()
                mock_resume.assert_not_called()


if __name__ == "__main__":
    unittest.main()
