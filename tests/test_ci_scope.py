"""PR selection must include shared inputs and default to full validation."""

import unittest
from unittest.mock import patch

from scripts.ci_scope import changed_paths, select


class ScopeTests(unittest.TestCase):
    def test_isolated_changes(self):
        self.assertEqual(select(["coworker/server.py", "docs/topic.md"]), {"python"})
        self.assertEqual(select(["tests/test_service.py", "pyproject.toml"]), {"python"})
        self.assertEqual(select(["surfaces/gui/src/page.tsx"]), {"gui"})
        self.assertEqual(select(["README.md", "docs/topic.md"]), set())

    def test_shared_unknown_and_mixed_changes(self):
        for paths in (
            [],
            [".github/workflows/ci.yml"],
            ["unmapped/input"],
            ["surfaces/gui/src/gallery/states.contract.json"],
            ["surfaces/gui/src/app.tsx", "coworker/model.py"],
        ):
            with self.subTest(paths=paths):
                self.assertEqual(select(paths), {"python", "gui"})

    @patch("scripts.ci_scope.subprocess.check_output")
    def test_merge_diff_keeps_deleted_paths_and_unusual_names(self, run):
        run.side_effect = [b"parent", b"coworker/old\0docs/new\nfile.md\0"]
        self.assertEqual(changed_paths("pull_request"), ["coworker/old", "docs/new\nfile.md"])
        self.assertIn("HEAD^2", run.call_args_list[0].args[0])
        self.assertIn("--no-renames", run.call_args.args[0])
        self.assertIn("-z", run.call_args.args[0])

    @patch("scripts.ci_scope.subprocess.check_output")
    def test_main_and_missing_merge_history_run_everything(self, run):
        self.assertEqual(select(changed_paths("push")), {"gui", "python"})
        run.assert_not_called()
        run.side_effect = OSError("git unavailable")
        self.assertEqual(select(changed_paths("pull_request")), {"gui", "python"})
