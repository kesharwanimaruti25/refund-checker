from __future__ import annotations

import unittest
from datetime import date, timedelta
from decimal import Decimal

from chai_corner import (
    Decision,
    RefundRequest,
    RuleStatus,
    check_rules,
    decide_refund,
    evaluate_refund,
    failed_rule_reasons,
)

PURCHASE = date(2026, 1, 1)


def request(**overrides: object) -> RefundRequest:
    data: dict[str, object] = {
        "purchase_date": PURCHASE,
        "has_bill": True,
        "is_opened": False,
        "amount": Decimal("499.00"),
    }
    data.update(overrides)
    return RefundRequest(**data)  # type: ignore[arg-type]


class RuleHelpersTests(unittest.TestCase):
    def test_single_failure_reason_unchanged(self) -> None:
        result = evaluate_refund(request(has_bill=False), refund_date=PURCHASE)
        self.assertEqual(result.reason, "Rule 2 failed: bill is required.")
        self.assertIsNone(result.payment_method)

    def test_multiple_failures_list_all_rules(self) -> None:
        result = evaluate_refund(
            request(has_bill=False, is_opened=True),
            refund_date=date(2026, 1, 10),
        )
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertEqual(
            result.reason,
            "Rule 1 failed: purchase is 9 days old (limit 7 days). "
            "Rule 2 failed: bill is required. "
            "Rule 3 failed: opened food or drink is not eligible for refund.",
        )

    def test_two_failures_bill_and_opened(self) -> None:
        result = evaluate_refund(request(has_bill=False, is_opened=True), refund_date=PURCHASE)
        self.assertEqual(
            result.reason,
            "Rule 2 failed: bill is required. "
            "Rule 3 failed: opened food or drink is not eligible for refund.",
        )

    def test_precedence_rejects_with_manager_amount(self) -> None:
        result = evaluate_refund(
            request(has_bill=False, is_opened=True, amount=Decimal("900.00")),
            refund_date=PURCHASE + timedelta(days=9),
        )
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertEqual(len(failed_rule_reasons(check_rules(
            days_since_purchase=9,
            has_bill=False,
            is_opened=True,
            amount=Decimal("900.00"),
        ))), 3)

    def test_decision_without_payment_method(self) -> None:
        self.assertEqual(
            decide_refund(days_since_purchase=7, has_bill=True, is_opened=False, amount=Decimal("500.00")),
            Decision.APPROVE,
        )
        self.assertEqual(
            decide_refund(days_since_purchase=7, has_bill=True, is_opened=False, amount=Decimal("500.01")),
            Decision.ASK_MANAGER,
        )
        self.assertEqual(
            decide_refund(days_since_purchase=8, has_bill=True, is_opened=False, amount=Decimal("100.00")),
            Decision.REJECT,
        )

    def test_check_rules_pending_state(self) -> None:
        checks = check_rules(days_since_purchase=None, has_bill=None, is_opened=None, amount=None)
        self.assertEqual([c.status for c in checks], [RuleStatus.PENDING] * 4)
        self.assertEqual([c.label for c in checks], ["Within 7 days", "Bill present", "Package unopened", "Up to INR 500"])

    def test_check_rules_boundaries(self) -> None:
        checks = check_rules(days_since_purchase=7, has_bill=True, is_opened=False, amount=Decimal("500.00"))
        self.assertEqual([c.status for c in checks], [RuleStatus.PASS] * 4)
        checks = check_rules(days_since_purchase=8, has_bill=True, is_opened=False, amount=Decimal("500.01"))
        self.assertEqual([c.status for c in checks], [RuleStatus.FAIL, RuleStatus.PASS, RuleStatus.PASS, RuleStatus.OVER_500])

    def test_rule_four_status_depends_on_decision(self) -> None:
        checks = check_rules(
            days_since_purchase=2,
            has_bill=True,
            is_opened=False,
            amount=Decimal("600.00"),
            decision=Decision.ASK_MANAGER,
        )
        self.assertEqual(checks[3].status, RuleStatus.MANAGER)
        checks = check_rules(
            days_since_purchase=9,
            has_bill=False,
            is_opened=False,
            amount=Decimal("600.00"),
            decision=Decision.REJECT,
        )
        self.assertEqual(checks[3].status, RuleStatus.OVER_500)
        checks = check_rules(
            days_since_purchase=2,
            has_bill=True,
            is_opened=False,
            amount=Decimal("600.00"),
            decision=Decision.REJECT,
        )
        self.assertEqual(checks[3].status, RuleStatus.OVER_500)

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            check_rules(days_since_purchase=-1, has_bill=True, is_opened=False, amount=Decimal("10.00"))
        with self.assertRaises(ValueError):
            check_rules(days_since_purchase=1, has_bill=True, is_opened=False, amount=Decimal("0.00"))
        with self.assertRaises(ValueError):
            decide_refund(days_since_purchase=-1, has_bill=True, is_opened=False, amount=Decimal("10.00"))


if __name__ == "__main__":
    unittest.main()
