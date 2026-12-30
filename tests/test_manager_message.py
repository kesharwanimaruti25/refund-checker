from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def plain_check(days: int, amount: str) -> str:
    answers = f"{days}\ny\nn\n{amount}\ncash\nno\n"
    completed = subprocess.run(
        [sys.executable, "refund.py", "--plain"],
        cwd=ROOT,
        input=answers,
        text=True,
        capture_output=True,
        check=True,
    )
    return completed.stdout


class ManagerMessageTests(unittest.TestCase):
    def test_over_500_asks_manager_when_eligible(self) -> None:
        output = plain_check(3, "500.01")
        self.assertIn("DECISION: ASK MANAGER", output)
        self.assertIn("[MANAGER] Rule 4", output)
        self.assertIn("Action: Ask the manager for the refund.", output)

    def test_failed_eligibility_still_rejects_over_500(self) -> None:
        output = plain_check(9, "600.00")
        self.assertIn("DECISION: REJECT", output)
        self.assertIn("[OVER 500] Rule 4", output)
        self.assertNotIn("Action: Ask the manager for the refund.", output)


if __name__ == "__main__":
    unittest.main()
