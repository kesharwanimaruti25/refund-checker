# AGENTS.md

## Project Overview

Python project implementing the customer refund decision checker for **Chai Corner Café**.

The authoritative source of truth is `Cafe refund SOP.pdf` in the repository root. When anything in this file conflicts with the PDF, the PDF wins. Read the PDF before changing decision logic.

Current state: only `AGENTS.md` and `Cafe refund SOP.pdf` exist. Scaffold the Python project (package, `pyproject.toml`, tests) following the conventions below when implementing.

## SOP: Standard Operating Procedure — Customer Refunds

Purpose: tell staff when a customer gets a refund.

### Refund Rules

1. A refund is allowed only within **7 days** of purchase.
2. The customer must show the **bill**.
3. Food or drink that has been **opened** gets no refund.
4. Refunds above **₹500** need **manager approval**.

### Decision

Evaluated in order:

1. If any of rules 1 to 3 fails → **Reject**.
2. If rules 1 to 3 pass and the amount is above **₹500** → **Ask manager**.
3. Otherwise → **Approve**.

### Refund Payment

Refunds are paid back the **same way the customer paid** (cash or UPI). The decision output must preserve or echo the original payment method so staff can issue the refund correctly; never convert between cash and UPI.

## Implementation Interpretations

These are engineering choices consistent with the SOP, not additional SOP rules:

- "Within 7 days of purchase": `(refund_date - purchase_date).days <= 7`. Day 7 is eligible, day 8 is not. Reject negative elapsed days (refund before purchase) as invalid input.
- "Above ₹500": strictly `amount > 500`. Exactly ₹500 is **Approve** when rules 1–3 pass.
- "Opened": any opened item in the refund request disqualifies the refund.
- Amounts are Indian rupees (₹): use `Decimal`, not `float`, quantized to 2 decimal places.
- Use `datetime.date` for purchase and refund dates; do not rely on naive string comparisons.

## Python Project Conventions

- Target Python 3.10+; standard library only unless a dependency is justified (none needed for core logic).
- Keep decision logic in a pure, side-effect-free function (e.g. `evaluate_refund(...) -> Decision`) taking structured input and returning a typed result containing the decision (`REJECT`, `ASK_MANAGER`, `APPROVE`), the reason/rule that determined it, and the refund payment method.
- Separate I/O (CLI, file parsing, API) from the decision core so rules are unit-testable without I/O.
- Use type hints, `dataclasses` or `Enum` for inputs/outputs, and `Decimal` for money.
- Validate inputs explicitly: missing bill, invalid dates, negative/zero amounts, and unsupported payment methods (only `cash` and `UPI`) must be handled cleanly rather than crashing.
- Do not add manager-approval, pouch/override, appeal, or partial-refund logic beyond what the SOP specifies.
- Never hardcode today's date in decision logic — pass the refund/request date in so tests are deterministic.

## Verification

- Unit tests covering every rule and decision branch, plus boundaries: day 7 vs day 8, ₹500.00 vs ₹500.01, bill missing, opened item, manager-approval case, and cash/UPI payment-method preservation.
- Run the test suite (`python -m pytest` or `python -m unittest discover`) and any configured lint/typecheck commands before finishing a change.

## Out of Scope / Unspecified by SOP

The SOP does not define multi-item partial refunds, lost bills, duplicate refunds, or refunds for non-cash/UPI methods. Do not invent such rules; surface them as explicit validation errors or ask for clarification if a request falls outside the SOP.
