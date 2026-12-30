from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from .models import PaymentMethod, RefundRequest
from .rules import evaluate_refund


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"invalid input: {exc}"}))
        return 1

    try:
        days = int(payload["days_since_purchase"])
        has_bill = bool(payload["has_bill"])
        is_opened = bool(payload["is_opened"])
        amount = Decimal(str(payload["amount"]))
        payment_method = PaymentMethod.parse(str(payload["payment_method"]))
        if days < 0:
            raise ValueError("days_since_purchase cannot be negative")
        if amount <= Decimal("0"):
            raise ValueError("amount must be greater than 0")
        amount = amount.quantize(Decimal("0.01"))
    except (KeyError, ValueError, InvalidOperation, TypeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1

    purchase_date = date(2026, 1, 1)
    refund_date = purchase_date + timedelta(days=days)
    request = RefundRequest(
        purchase_date=purchase_date,
        has_bill=has_bill,
        is_opened=is_opened,
        amount=amount,
        payment_method=payment_method,
    )
    try:
        result = evaluate_refund(request, refund_date=refund_date)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "decision": result.decision.value,
                "decision_key": result.decision.name,
                "reason": result.reason,
                "payment_method": result.payment_method.value,
                "amount": str(amount),
                "days_since_purchase": days,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
