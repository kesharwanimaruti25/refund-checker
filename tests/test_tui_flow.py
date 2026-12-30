from __future__ import annotations

import os
import re
import unittest
from datetime import date
from decimal import Decimal

from textual.widgets import Input, Static

from chai_corner import Decision, PaymentMethod, RefundRequest, evaluate_refund
from chai_corner.tui import HEADER_LINE, LOGO, STEAM_FRAMES, TAGLINE, RefundApp, WizardState


def widget_text(app: RefundApp, widget_id: str) -> str:
    selector = widget_id if widget_id.startswith("#") else f"#{widget_id}"
    return re.sub(r"\[/?(?:#[0-9A-Fa-f]{6})?\]", "", str(app.query_one(selector, Static).content))


def slip_text(app: RefundApp, widget_id: str) -> str:
    return widget_text(app, widget_id)


async def answer_days(pilot, value: str) -> None:
    await pilot.press(*list(value), "enter")


async def answer_amount(pilot, value: str) -> None:
    await pilot.press(*list(value), "enter")


class TextualFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_welcome_and_keybar(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(80, 24)) as pilot:
            self.assertIn("Press Enter to start", widget_text(pilot.app, "#start-hint"))
            self.assertEqual(widget_text(pilot.app, "#logo"), LOGO)
            self.assertEqual(widget_text(pilot.app, "#tagline"), TAGLINE)
            self.assertEqual(widget_text(pilot.app, "#topbar-left"), HEADER_LINE)
            self.assertEqual(
                widget_text(pilot.app, "#keybar"),
                "Enter start   Ctrl+C quit",
            )
            await pilot.press("enter")
            self.assertEqual(pilot.app.phase, "question")
            self.assertEqual(pilot.app.state.step, 0)
            keybar = widget_text(pilot.app, "#keybar")
            self.assertIn("Enter next", keybar)
            self.assertNotIn("y/n", keybar)
            self.assertNotIn("N new check", keybar)

    async def test_approve_collects_payment_only_after_decision(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(80, 24)) as pilot:
            await pilot.press("enter")
            await answer_days(pilot, "3")
            self.assertEqual(pilot.app.state.step, 1)
            self.assertIn("y/n", widget_text(pilot.app, "#keybar"))
            await pilot.press("y")
            self.assertEqual(pilot.app.state.step, 2)
            self.assertIn("y/n", widget_text(pilot.app, "#keybar"))
            await pilot.press("n")
            self.assertEqual(pilot.app.state.step, 3)
            self.assertNotIn("y/n", widget_text(pilot.app, "#keybar"))
            await answer_amount(pilot, "499.00")
            self.assertEqual(pilot.app.state.decision, Decision.APPROVE)
            self.assertIsNone(pilot.app.state.payment_method)
            self.assertEqual(pilot.app.state.step, 4)
            await pilot.press("enter")
            self.assertEqual(pilot.app.state.payment_method, PaymentMethod.CASH)
            self.assertEqual(pilot.app.phase, "result")
            self.assertEqual(pilot.app.state.result.payment_method, PaymentMethod.CASH)
            stamp = widget_text(pilot.app, "#decision-body")
            self.assertIn("APPROVED", stamp)
            self.assertIn("Refund via: CASH", stamp)
            keybar = widget_text(pilot.app, "#keybar")
            self.assertIn("N new check", keybar)
            self.assertIn("E edit answers", keybar)

    async def test_ask_manager_skips_payment_step_and_shows_manager(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(80, 24)) as pilot:
            await pilot.press("enter")
            await answer_days(pilot, "3")
            await pilot.press("y", "n")
            await answer_amount(pilot, "600.00")
            self.assertEqual(pilot.app.phase, "result")
            self.assertIsNone(pilot.app.state.payment_method)
            self.assertIn("ASK MANAGER", widget_text(pilot.app, "#decision-body"))
            self.assertIn("Ask the manager for the refund", widget_text(pilot.app, "#decision-body"))
            slip = slip_text(pilot.app, "result-slip")
            self.assertIn("MANAGER", slip)
            self.assertNotIn("FAIL", slip)

    async def test_reject_with_over_500_shows_over_500(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(80, 24)) as pilot:
            await pilot.press("enter")
            await answer_days(pilot, "9")
            await pilot.press("y", "n")
            await answer_amount(pilot, "600.00")
            self.assertEqual(pilot.app.phase, "result")
            self.assertEqual(pilot.app.state.decision, Decision.REJECT)
            self.assertIn("REJECTED", widget_text(pilot.app, "#decision-body"))
            self.assertNotIn("Ask the manager for the refund", widget_text(pilot.app, "#decision-body"))
            slip = slip_text(pilot.app, "result-slip")
            amount_row = next(line for line in slip.splitlines() if line.startswith("Up to INR 500"))
            self.assertIn("OVER 500", amount_row)
            self.assertNotIn("MANAGER", amount_row)
            self.assertNotIn("FAIL", amount_row)

    async def test_steam_stops_after_two_seconds(self) -> None:
        async with RefundApp(no_motion=False).run_test(size=(80, 24)) as pilot:
            await pilot.pause(2.4)
            self.assertIsNone(pilot.app._steam_interval)
            self.assertEqual(
                widget_text(pilot.app, "#steam"),
                STEAM_FRAMES[-1],
            )

    async def test_no_color_keeps_states_readable(self) -> None:
        os.environ["NO_COLOR"] = "1"
        try:
            async with RefundApp(no_motion=True).run_test(size=(80, 24)) as pilot:
                self.assertFalse(pilot.app.use_color)
                await pilot.press("enter")
                await answer_days(pilot, "0")
                await pilot.press("n", "n")
                await answer_amount(pilot, "100.00")
                self.assertIn("REJECTED", widget_text(pilot.app, "#decision-body"))
                self.assertIn("FAIL", slip_text(pilot.app, "result-slip"))
                self.assertIn("PASS", slip_text(pilot.app, "result-slip"))
        finally:
            os.environ.pop("NO_COLOR", None)


class DecisionWithoutPaymentTests(unittest.TestCase):
    def test_decision_reached_before_payment_method(self) -> None:
        request = RefundRequest(
            purchase_date=date(2026, 1, 1),
            has_bill=True,
            is_opened=False,
            amount=Decimal("600.00"),
            payment_method=None,
        )
        self.assertEqual(
            evaluate_refund(request, refund_date=date(2026, 1, 4)).decision,
            Decision.ASK_MANAGER,
        )

    def test_wizard_state_checks_use_expected_statuses(self) -> None:
        state = WizardState(days=9, has_bill=True, is_opened=False, amount=Decimal("600.00"))
        state.decision = Decision.REJECT
        self.assertEqual(state.checks()[3].status.value, "OVER 500")
        state = WizardState(days=3, has_bill=True, is_opened=False, amount=Decimal("600.00"))
        state.decision = Decision.ASK_MANAGER
        self.assertEqual(state.checks()[3].status.value, "MANAGER")


if __name__ == "__main__":
    unittest.main()
