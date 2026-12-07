"""Unit tests for skills/babysit-pr/scripts/pr-wait."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "skills" / "babysit-pr" / "scripts" / "pr-wait"


def load_pr_wait():
    loader = importlib.machinery.SourceFileLoader("pr_wait_mod", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader("pr_wait_mod", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


pr_wait = load_pr_wait()


def make_pr(
    *,
    state: str = "OPEN",
    head: str = "1111111abcdef",
    base: str = "main",
    base_oid: str = "aaaaaaa000000",
    merge_state: str = "CLEAN",
    comments: list | None = None,
    reviews: list | None = None,
    threads: list | None = None,
) -> dict:
    return {
        "url": "https://github.com/acme/repo/pull/42",
        "state": state,
        "headRefOid": head,
        "baseRefName": base,
        "mergeStateStatus": merge_state,
        "author": {"login": "alice"},
        "viewer": "alice",
        "baseRef": {"target": {"oid": base_oid}},
        "comments": {"nodes": comments or []},
        "reviews": {"nodes": reviews or []},
        "reviewThreads": {"nodes": threads or []},
    }


class WatcherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.state_dir = Path(self.tmpdir.name)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def _watcher(self, until: str = "ready", wait_bots: tuple[str, ...] = (), no_checks_polls: int = 2):
        w = pr_wait.Watcher(
            "acme/repo",
            42,
            until=until,
            interval=5,
            wait_bots=wait_bots,
            no_checks_polls=no_checks_polls,
            state_dir=self.state_dir,
        )
        w.required = set()
        return w

    def test_ready_passes_without_external_review_bots(self) -> None:
        w = self._watcher(until="ready")
        checks = {"ci/test": {"name": "ci/test", "bucket": "pass", "link": "https://ci/1", "description": ""}}

        with (
            mock.patch.object(w, "fetch_pr", return_value=make_pr()),
            mock.patch.object(w, "fetch_checks", return_value=checks),
            mock.patch.object(w, "behind", return_value=""),
        ):
            # Poll 1 establishes stable snapshot
            w.poll()
            # Poll 2 confirms stable green checks and exits 0 without waiting for Greptile/Macroscope
            buf = io.StringIO()
            with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                w.poll()
            self.assertEqual(ctx.exception.code, 0)
            self.assertIn("ready on 1111111", buf.getvalue())

    def test_ready_passes_after_no_checks_grace_window(self) -> None:
        w = self._watcher(until="ready", no_checks_polls=2)

        with (
            mock.patch.object(w, "fetch_pr", return_value=make_pr()),
            mock.patch.object(w, "fetch_checks", return_value={}),
            mock.patch.object(w, "behind", return_value=""),
        ):
            # Poll 1: 1/2 empty polls
            w.poll()
            # Poll 2: reaches no_checks_polls=2 and finishes cleanly
            buf = io.StringIO()
            with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                w.poll()
            self.assertEqual(ctx.exception.code, 0)
            self.assertIn("no CI checks configured", buf.getvalue())

    def test_ready_blocks_on_unresolved_thread(self) -> None:
        w = self._watcher(until="ready")
        checks = {"ci/test": {"name": "ci/test", "bucket": "pass", "link": "https://ci/1", "description": ""}}
        pr = make_pr(
            threads=[
                {
                    "isResolved": False,
                    "path": "app.py",
                    "line": 12,
                    "comments": {
                        "nodes": [
                            {
                                "id": "t1",
                                "url": "https://github.com/acme/repo/pull/42#discussion_r1",
                                "body": "Please fix this bug.",
                                "author": {"login": "bob", "__typename": "User"},
                            }
                        ]
                    },
                }
            ]
        )

        with (
            mock.patch.object(w, "fetch_pr", return_value=pr),
            mock.patch.object(w, "fetch_checks", return_value=checks),
        ):
            w.poll()
            buf = io.StringIO()
            with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                w.poll()
            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("unresolved threads", buf.getvalue())

    def test_ready_blocks_on_behind_branch(self) -> None:
        w = self._watcher(until="ready")
        checks = {"ci/test": {"name": "ci/test", "bucket": "pass", "link": "https://ci/1", "description": ""}}

        with (
            mock.patch.object(w, "fetch_pr", return_value=make_pr(merge_state="BEHIND")),
            mock.patch.object(w, "fetch_checks", return_value=checks),
        ):
            w.poll()
            buf = io.StringIO()
            with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                w.poll()
            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("BEHIND", buf.getvalue())

    def test_dirty_exits_immediately(self) -> None:
        w = self._watcher(until="ready")
        with (
            mock.patch.object(w, "fetch_pr", return_value=make_pr(merge_state="DIRTY")),
            mock.patch.object(w, "fetch_checks", return_value={}),
        ):
            buf = io.StringIO()
            with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                w.poll()
            self.assertEqual(ctx.exception.code, 1)
            self.assertIn("DIRTY", buf.getvalue())

    def test_opt_in_wait_bot_waits_until_bot_finishes(self) -> None:
        w = self._watcher(until="ready", wait_bots=("greptile",))
        checks = {"ci/test": {"name": "ci/test", "bucket": "pass", "link": "https://ci/1", "description": ""}}

        with (
            mock.patch.object(w, "fetch_pr", return_value=make_pr()),
            mock.patch.object(w, "fetch_checks", return_value=checks),
            mock.patch.object(w, "behind", return_value=""),
        ):
            # Polls 1 & 2 stay running because opt-in greptile has not finished yet
            w.poll()
            w.poll()

        pr_with_bot = make_pr(
            reviews=[
                {
                    "id": "r1",
                    "url": "https://github.com/acme/repo/pull/42#pullrequestreview-1",
                    "state": "COMMENTED",
                    "body": "Confidence score: 5/5",
                    "commit": {"oid": "1111111abcdef"},
                    "author": {"login": "greptile-apps", "__typename": "Bot"},
                }
            ]
        )
        with (
            mock.patch.object(w, "fetch_pr", return_value=pr_with_bot),
            mock.patch.object(w, "fetch_checks", return_value=checks),
            mock.patch.object(w, "behind", return_value=""),
        ):
            buf = io.StringIO()
            with redirect_stdout(buf), self.assertRaises(SystemExit) as ctx:
                w.poll()
            self.assertEqual(ctx.exception.code, 0)
            self.assertIn("ready on 1111111", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
