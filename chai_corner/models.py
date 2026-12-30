from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class PaymentMethod(Enum):
    CASH = "cash"
    UPI = "upi"

    @classmethod
    def parse(cls, value: str) -> "PaymentMethod":
        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized:
                return member
        raise ValueError("payment method must be 'cash' or 'upi'")


class Decision(Enum):
    REJECT = "Reject"
    ASK_MANAGER = "Ask manager"
    APPROVE = "Approve"


class RuleStatus(Enum):
    PENDING = "PENDING"
    PASS = "PASS"
    FAIL = "FAIL"
    MANAGER = "MANAGER"
    OVER_500 = "OVER 500"


@dataclass(frozen=True)
class RuleCheck:
    number: int
    label: str
    status: RuleStatus
    detail: str


@dataclass(frozen=True)
class RefundRequest:
    purchase_date: date
    has_bill: bool
    is_opened: bool
    amount: Decimal
    payment_method: PaymentMethod | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError("amount must be a Decimal")
        if self.amount <= Decimal("0.00"):
            raise ValueError("amount must be greater than 0")


@dataclass(frozen=True)
class RefundResult:
    decision: Decision
    reason: str
    payment_method: PaymentMethod | None
