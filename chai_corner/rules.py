from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from .models import Decision, RefundRequest, RefundResult, RuleCheck, RuleStatus

MAX_REFUND_DAYS = 7
MANAGER_APPROVAL_THRESHOLD = Decimal("500.00")
AMOUNT_QUANTUM = Decimal("0.01")

RULE_LABELS = (
    "Within 7 days",
    "Bill present",
    "Package unopened",
    "Up to INR 500",
)

RULE_FAILURE_DETAILS = (
    "bill is required",
    "opened food or drink is not eligible for refund",
)


def _quantize_amount(amount: Decimal) -> Decimal:
    return amount.quantize(AMOUNT_QUANTUM, rounding=ROUND_HALF_UP)


def check_rules(
    *,
    days_since_purchase: int | None,
    has_bill: bool | None,
    is_opened: bool | None,
    amount: Decimal | None,
    decision: Decision | None = None,
) -> tuple[RuleCheck, ...]:
    """Return the live status of all four SOP rules for partial or complete input."""
    if days_since_purchase is not None and days_since_purchase < 0:
        raise ValueError("days since purchase cannot be negative")
    if amount is not None and amount <= Decimal("0.00"):
        raise ValueError("amount must be greater than 0")

    if days_since_purchase is None:
        r1 = RuleCheck(1, RULE_LABELS[0], RuleStatus.PENDING, "pending")
    elif days_since_purchase > MAX_REFUND_DAYS:
        r1 = RuleCheck(
            1,
            RULE_LABELS[0],
            RuleStatus.FAIL,
            f"purchase is {days_since_purchase} days old (limit {MAX_REFUND_DAYS} days)",
        )
    else:
        r1 = RuleCheck(
            1,
            RULE_LABELS[0],
            RuleStatus.PASS,
            f"{days_since_purchase} day(s) since purchase",
        )

    if has_bill is None:
        r2 = RuleCheck(2, RULE_LABELS[1], RuleStatus.PENDING, "pending")
    elif has_bill:
        r2 = RuleCheck(2, RULE_LABELS[1], RuleStatus.PASS, "bill shown")
    else:
        r2 = RuleCheck(2, RULE_LABELS[1], RuleStatus.FAIL, RULE_FAILURE_DETAILS[0])

    if is_opened is None:
        r3 = RuleCheck(3, RULE_LABELS[2], RuleStatus.PENDING, "pending")
    elif is_opened:
        r3 = RuleCheck(3, RULE_LABELS[2], RuleStatus.FAIL, RULE_FAILURE_DETAILS[1])
    else:
        r3 = RuleCheck(3, RULE_LABELS[2], RuleStatus.PASS, "unopened")

    if amount is None:
        r4 = RuleCheck(4, RULE_LABELS[3], RuleStatus.PENDING, "pending")
    else:
        quantized = _quantize_amount(amount)
        if quantized > MANAGER_APPROVAL_THRESHOLD:
            status = RuleStatus.MANAGER if decision == Decision.ASK_MANAGER else RuleStatus.OVER_500
            detail = f"INR {quantized} (above {MANAGER_APPROVAL_THRESHOLD})"
        else:
            status = RuleStatus.PASS
            detail = f"INR {quantized} (within {MANAGER_APPROVAL_THRESHOLD} limit)"
        r4 = RuleCheck(4, RULE_LABELS[3], status, detail)

    return (r1, r2, r3, r4)


def failed_rule_reasons(checks: tuple[RuleCheck, ...] | list[RuleCheck]) -> tuple[str, ...]:
    """Format every failing rule in SOP order."""
    return tuple(
        f"Rule {check.number} failed: {check.detail}."
        for check in checks
        if check.status is RuleStatus.FAIL
    )


def _decide(days_since_purchase: int, has_bill: bool, is_opened: bool, amount: Decimal) -> tuple[Decision, str]:
    checks = check_rules(
        days_since_purchase=days_since_purchase,
        has_bill=has_bill,
        is_opened=is_opened,
        amount=amount,
    )
    failures = failed_rule_reasons(checks)
    if failures:
        return Decision.REJECT, " ".join(failures)
    if amount > MANAGER_APPROVAL_THRESHOLD:
        return (
            Decision.ASK_MANAGER,
            f"Rules 1-3 passed but amount is {amount} (> {MANAGER_APPROVAL_THRESHOLD}); manager approval required.",
        )
    return (
        Decision.APPROVE,
        f"Rules 1-3 passed and amount is {amount} (within {MANAGER_APPROVAL_THRESHOLD} limit).",
    )


def decide_refund(*, days_since_purchase: int, has_bill: bool, is_opened: bool, amount: Decimal) -> Decision:
    """Decide a refund without requiring a payment method."""
    if days_since_purchase < 0:
        raise ValueError("days since purchase cannot be negative")
    if not isinstance(amount, Decimal):
        raise TypeError("amount must be a Decimal")
    if amount <= Decimal("0.00"):
        raise ValueError("amount must be greater than 0")
    decision, _ = _decide(days_since_purchase, has_bill, is_opened, _quantize_amount(amount))
    return decision


def evaluate_refund(request: RefundRequest, *, refund_date: date) -> RefundResult:
    """Evaluate a refund request against the Chai Corner Cafe SOP.

    Rules 1 to 3 are checked first; any failure rejects the refund and every
    failed rule is reported. Only when 1 to 3 pass does the amount decide
    between manager approval and approval. The payment method is optional here
    so a decision can be reached before the customer's payment method is known.
    """
    if not isinstance(refund_date, date):
        raise TypeError("refund_date must be a date")

    amount = _quantize_amount(request.amount)
    elapsed_days = (refund_date - request.purchase_date).days
    if elapsed_days < 0:
        raise ValueError("refund date cannot be before purchase date")

    decision, reason = _decide(elapsed_days, request.has_bill, request.is_opened, amount)
    return RefundResult(decision, reason, request.payment_method)
