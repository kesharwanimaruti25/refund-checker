from __future__ import annotations

import unittest
from datetime import date, timedelta
from decimal import Decimal

from chai_corner import Decision, PaymentMethod, RefundRequest, evaluate_refund


def make_request(**overrides: object) -> RefundRequest:
    base = {
        "purchase_date": date(2026, 1, 1),
        "has_bill": True,
        "is_opened": False,
        "amount": Decimal("200.00"),
        "payment_method": PaymentMethod.CASH,
    }
    base.update(overrides)
    return RefundRequest(**base)  # type: ignore[arg-type]


class EvaluateRefundTests(unittest.TestCase):
    def test_rejects_when_older_than_7_days(self) -> None:
        request = make_request()
        result = evaluate_refund(request, refund_date=request.purchase_date + timedelta(days=8))
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertIn("Rule 1", result.reason)

    def test_accepts_day_7_boundary(self) -> None:
        request = make_request(amount=Decimal("100.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date + timedelta(days=7))
        self.assertEqual(result.decision, Decision.APPROVE)

    def test_rejects_day_8_boundary(self) -> None:
        request = make_request(amount=Decimal("100.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date + timedelta(days=8))
        self.assertEqual(result.decision, Decision.REJECT)

    def test_rejects_when_bill_missing(self) -> None:
        request = make_request(has_bill=False)
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertIn("Rule 2", result.reason)

    def test_rejects_when_item_opened(self) -> None:
        request = make_request(is_opened=True)
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertIn("Rule 3", result.reason)

    def test_approves_when_rules_pass_and_amount_is_500(self) -> None:
        request = make_request(amount=Decimal("500.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.APPROVE)

    def test_asks_manager_when_amount_above_500(self) -> None:
        request = make_request(amount=Decimal("500.01"))
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.ASK_MANAGER)
        self.assertIn("manager approval", result.reason.lower())

    def test_approves_normal_case(self) -> None:
        request = make_request(amount=Decimal("350.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date + timedelta(days=2))
        self.assertEqual(result.decision, Decision.APPROVE)

    def test_rule_order_rejects_over_manager_case(self) -> None:
        # Amount would require manager, but rule 1 fails first.
        request = make_request(amount=Decimal("900.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date + timedelta(days=10))
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertIn("Rule 1", result.reason)

    def test_rejects_before_manager_when_bill_missing(self) -> None:
        request = make_request(has_bill=False, amount=Decimal("900.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertIn("Rule 2", result.reason)

    def test_rejects_before_manager_when_opened(self) -> None:
        request = make_request(is_opened=True, amount=Decimal("900.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertIn("Rule 3", result.reason)

    def test_preserves_cash_payment_method(self) -> None:
        request = make_request(payment_method=PaymentMethod.CASH, amount=Decimal("100.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.payment_method, PaymentMethod.CASH)

    def test_preserves_upi_payment_method(self) -> None:
        request = make_request(payment_method=PaymentMethod.UPI, amount=Decimal("100.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.payment_method, PaymentMethod.UPI)

    def test_preserves_payment_method_on_reject(self) -> None:
        request = make_request(payment_method=PaymentMethod.UPI, has_bill=False)
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.REJECT)
        self.assertEqual(result.payment_method, PaymentMethod.UPI)

    def test_preserves_payment_method_on_manager_case(self) -> None:
        request = make_request(payment_method=PaymentMethod.CASH, amount=Decimal("600.00"))
        result = evaluate_refund(request, refund_date=request.purchase_date)
        self.assertEqual(result.decision, Decision.ASK_MANAGER)
        self.assertEqual(result.payment_method, PaymentMethod.CASH)

    def test_rejects_negative_elapsed_days_as_invalid(self) -> None:
        request = make_request()
        with self.assertRaises(ValueError):
            evaluate_refund(request, refund_date=request.purchase_date - timedelta(days=1))

    def test_invalid_amount_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_request(amount=Decimal("0.00"))
        with self.assertRaises(ValueError):
            make_request(amount=Decimal("-10.00"))

    def test_payment_method_parse(self) -> None:
        self.assertEqual(PaymentMethod.parse("cash"), PaymentMethod.CASH)
        self.assertEqual(PaymentMethod.parse("UPI"), PaymentMethod.UPI)
        self.assertEqual(PaymentMethod.parse("  Cash  "), PaymentMethod.CASH)
        with self.assertRaises(ValueError):
            PaymentMethod.parse("card")


if __name__ == "__main__":
    unittest.main()
