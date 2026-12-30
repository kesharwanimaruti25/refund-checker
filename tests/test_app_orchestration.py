from __future__ import annotations

import unittest
from unittest.mock import patch

import refund


class IntroGateTests(unittest.TestCase):
    def test_flags_skip_intro(self) -> None:
        with patch.object(refund.sys, "stdout") as stdout, patch.object(refund.sys, "stdin") as stdin:
            stdout.isatty.return_value = True
            stdin.isatty.return_value = True
            with patch.object(refund, "_terminal_size", return_value=(80, 24)), patch.object(
                refund, "_node_available", return_value=True
            ), patch.object(refund.os.path, "isdir", return_value=True), patch.object(
                refund.os.path, "isfile", return_value=True
            ):
                self.assertTrue(refund._intro_should_run(set()))
                self.assertFalse(refund._intro_should_run({"--no-intro"}))
                self.assertFalse(refund._intro_should_run({"--no-motion"}))

    def test_non_tty_and_small_terminal_skip_intro(self) -> None:
        with patch.object(refund.sys, "stdout") as stdout, patch.object(refund.sys, "stdin") as stdin:
            stdout.isatty.return_value = False
            stdin.isatty.return_value = True
            self.assertFalse(refund._intro_should_run(set()))
            stdout.isatty.return_value = True
            with patch.object(refund, "_terminal_size", return_value=(79, 24)):
                self.assertFalse(refund._intro_should_run(set()))
            with patch.object(refund, "_terminal_size", return_value=(80, 23)):
                self.assertFalse(refund._intro_should_run(set()))

    def test_missing_node_or_packages_skip_intro(self) -> None:
        with patch.object(refund.sys, "stdout") as stdout, patch.object(refund.sys, "stdin") as stdin:
            stdout.isatty.return_value = True
            stdin.isatty.return_value = True
            with patch.object(refund, "_terminal_size", return_value=(80, 24)), patch.object(
                refund, "_node_available", return_value=False
            ):
                self.assertFalse(refund._intro_should_run(set()))
            with patch.object(refund, "_terminal_size", return_value=(80, 24)), patch.object(
                refund, "_node_available", return_value=True
            ), patch.object(refund.os.path, "isdir", return_value=False):
                self.assertFalse(refund._intro_should_run(set()))

    def test_usage_lists_all_flags(self) -> None:
        usage = refund._usage()
        for flag in ("--tui", "--ink", "--plain", "--no-intro", "--no-motion"):
            self.assertIn(flag, usage)

    def test_main_non_tty_uses_plain_cli(self) -> None:
        with patch.object(refund.sys, "stdout") as stdout, patch.object(
            refund, "run_cli", return_value=0
        ) as cli:
            stdout.isatty.return_value = False
            self.assertEqual(refund.main(), 0)
            cli.assert_called_once()

    def test_main_default_interactive_runs_intro_then_textual(self) -> None:
        with patch.object(refund.sys, "stdout") as stdout, patch.object(refund.sys, "stdin") as stdin:
            stdout.isatty.return_value = True
            stdin.isatty.return_value = True
            with patch.object(refund, "_textual_available", return_value=True), patch.object(
                refund, "_intro_should_run", return_value=True
            ) as gate, patch.object(refund, "_run_intro", return_value=0) as intro, patch.object(
                refund, "_run_textual_tui", return_value=0
            ) as tui:
                with patch.object(refund.sys, "argv", ["refund.py"]):
                    self.assertEqual(refund.main(), 0)
                gate.assert_called_once()
                intro.assert_called_once()
                tui.assert_called_once_with(no_motion=False)

    def test_main_intro_ctrl_c_stops_before_textual(self) -> None:
        with patch.object(refund.sys, "stdout") as stdout, patch.object(refund.sys, "stdin") as stdin:
            stdout.isatty.return_value = True
            stdin.isatty.return_value = True
            with patch.object(refund, "_textual_available", return_value=True), patch.object(
                refund, "_intro_should_run", return_value=True
            ), patch.object(refund, "_run_intro", return_value=130), patch.object(
                refund, "_run_textual_tui", return_value=0
            ) as tui:
                with patch.object(refund.sys, "argv", ["refund.py"]):
                    self.assertEqual(refund.main(), 130)
                tui.assert_not_called()

    def test_main_intro_failure_continues_to_textual(self) -> None:
        with patch.object(refund.sys, "stdout") as stdout, patch.object(refund.sys, "stdin") as stdin:
            stdout.isatty.return_value = True
            stdin.isatty.return_value = True
            with patch.object(refund, "_textual_available", return_value=True), patch.object(
                refund, "_intro_should_run", return_value=True
            ), patch.object(refund, "_run_intro", return_value=1), patch.object(
                refund, "_run_textual_tui", return_value=0
            ) as tui:
                with patch.object(refund.sys, "argv", ["refund.py"]):
                    self.assertEqual(refund.main(), 0)
                tui.assert_called_once()


if __name__ == "__main__":
    unittest.main()
