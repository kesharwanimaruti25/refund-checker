#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from chai_corner import Decision, PaymentMethod, RefundRequest, evaluate_refund
from chai_corner import branding

ROOT = os.path.dirname(os.path.abspath(__file__))
TUI_DIR = os.path.join(ROOT, "tui")


def _supports_color() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


COLOR = _supports_color()
RESET = "\033[0m" if COLOR else ""
BOLD = "\033[1m" if COLOR else ""
DIM = "\033[2m" if COLOR else ""
GREEN = "\033[32m" if COLOR else ""
YELLOW = "\033[33m" if COLOR else ""
RED = "\033[31m" if COLOR else ""
CYAN = "\033[36m" if COLOR else ""


def _style(text: str, *codes: str) -> str:
    if not codes:
        return text
    return f"{''.join(codes)}{text}{RESET}"


def _prompt(text: str) -> str:
    try:
        return input(text)
    except EOFError:
        print()
        raise SystemExit(1)


def _print_banner() -> None:
    line = "=" * 52
    print(_style(line, CYAN))
    print(_style("  Chai Corner Cafe - Refund Decision Checker", BOLD, CYAN))
    print(_style(line, CYAN))
    print(_style("  Let's check this refund request step by step.", DIM))
    print()


def _ask_yes_no(question: str) -> bool:
    while True:
        answer = _prompt(f"{question} (yes/no): ").strip().lower()
        if answer in {"yes", "y"}:
            return True
        if answer in {"no", "n"}:
            return False
        print(_style("  Please answer with yes or no.", YELLOW))


def _ask_days_since_purchase() -> int:
    while True:
        raw = _prompt("How many days ago was the purchase? ").strip()
        try:
            days = int(raw)
        except ValueError:
            print(_style("  Please enter a whole number of days (e.g. 0, 3, 7).", YELLOW))
            continue
        if days < 0:
            print(_style("  Days since purchase cannot be negative.", YELLOW))
            continue
        return days


def _ask_amount() -> Decimal:
    while True:
        raw = _prompt("What is the refund amount (INR)? ").strip().replace(",", "").replace("₹", "")
        try:
            amount = Decimal(raw)
        except (InvalidOperation, ValueError):
            print(_style("  Please enter a valid amount (e.g. 250 or 500.00).", YELLOW))
            continue
        if amount <= Decimal("0"):
            print(_style("  Amount must be greater than 0.", YELLOW))
            continue
        if amount != amount.quantize(Decimal("0.01")):
            amount = amount.quantize(Decimal("0.01"))
        return amount


def _ask_payment_method() -> PaymentMethod:
    while True:
        raw = _prompt("How did the customer pay? (cash/upi): ").strip()
        try:
            return PaymentMethod.parse(raw)
        except ValueError:
            print(_style("  Please enter cash or upi.", YELLOW))


def _print_check(label: str, passed: bool, detail: str) -> None:
    mark = _style("[PASS]", GREEN, BOLD) if passed else _style("[FAIL]", RED, BOLD)
    print(f"  {mark} {label}: {detail}")


def _print_summary(request: RefundRequest, days: int, decision: Decision) -> None:
    print()
    print(_style("Reviewing request...", BOLD))
    _print_check("Rule 1 - Within 7 days", days <= 7, f"{days} day(s) since purchase")
    _print_check("Rule 2 - Bill present", request.has_bill, "bill shown" if request.has_bill else "no bill")
    _print_check("Rule 3 - Package unopened", not request.is_opened, "unopened" if not request.is_opened else "opened")
    amount_ok = request.amount <= Decimal("500.00")
    if amount_ok:
        _print_check("Rule 4 - Amount check", True, f"INR {request.amount} (no manager approval needed)")
    else:
        status = "MANAGER" if decision is Decision.ASK_MANAGER else "OVER 500"
        detail = "ask the manager for the refund" if decision is Decision.ASK_MANAGER else "above INR 500"
        print(f"  {_style(f'[{status}]', YELLOW, BOLD)} Rule 4 - Amount check: INR {request.amount} ({detail})")
    print()


def _print_result(decision: Decision, reason: str, payment_method: PaymentMethod) -> None:
    color = GREEN if decision == Decision.APPROVE else YELLOW if decision == Decision.ASK_MANAGER else RED
    line = "-" * 52
    print(_style(line, color))
    print(_style(f"  DECISION: {decision.value.upper()}", BOLD, color))
    print(_style(line, color))
    print(f"  Reason: {reason}")
    if decision is Decision.ASK_MANAGER:
        print(_style("  Action: Ask the manager for the refund.", BOLD, YELLOW))
    print(f"  Refund via: {payment_method.value.upper()} (same method as original payment)")
    print(_style(line, color))
    print()


def run_cli_once() -> None:
    total = 5
    days = _ask_days_since_purchase()
    print(_style("  Got it - purchase is within 7 days." if days <= 7 else "  Noted - this is more than 7 days ago.", DIM))
    has_bill = _ask_yes_no("Does the customer have the bill?")
    print(_style("  Got it." if has_bill else "  Noted - no bill available.", DIM))
    is_opened = _ask_yes_no("Is the food/drink package opened?")
    print(_style("  Noted - package is opened." if is_opened else "  Got it - package is unopened.", DIM))
    amount = _ask_amount()
    print(_style("  Noted - amount is above INR 500." if amount > Decimal("500.00") else "  Got it.", DIM))
    payment_method = _ask_payment_method()
    print(_style(f"  Got it - refund will be returned via {payment_method.value.upper()} if approved.", DIM))

    purchase_date = date(2026, 1, 1)
    refund_date = purchase_date + timedelta(days=days)
    request = RefundRequest(
        purchase_date=purchase_date,
        has_bill=has_bill,
        is_opened=is_opened,
        amount=amount,
        payment_method=payment_method,
    )
    result = evaluate_refund(request, refund_date=refund_date)
    _print_summary(request, days, result.decision)
    _print_result(result.decision, result.reason, result.payment_method)


def run_cli() -> int:
    _print_banner()
    while True:
        run_cli_once()
        try:
            again = _prompt("Check another refund request? (yes/no): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        while again not in {"yes", "y", "no", "n"}:
            again = _prompt("Please answer yes or no: ").strip().lower()
        if again in {"no", "n"}:
            break
        print()
        print(_style("Starting a new refund check...", DIM))
        print()
    print(_style("Thank you for using Chai Corner Refund Checker.", CYAN))
    return 0


def _node_available() -> bool:
    return all(shutil.which(tool) is not None for tool in ("node", "npm", "npx"))


def _textual_available() -> bool:
    try:
        import textual  # noqa: F401
    except ImportError:
        return False
    return True


def _terminal_size() -> tuple[int, int]:
    try:
        size = os.get_terminal_size(sys.stdout.fileno())
        return size.columns, size.lines
    except OSError:
        return 0, 0


def _intro_should_run(args: set[str]) -> bool:
    if "--no-intro" in args or "--no-motion" in args:
        return False
    if not sys.stdout.isatty() or not sys.stdin.isatty():
        return False
    cols, rows = _terminal_size()
    if cols < 80 or rows < 24:
        return False
    if not _node_available() or not os.path.isdir(os.path.join(TUI_DIR, "node_modules")):
        return False
    return os.path.isfile(os.path.join(TUI_DIR, "src", "intro.tsx"))


def _run_intro() -> int:
    env = os.environ.copy()
    env["CHAI_BRAND_JSON"] = json.dumps(
        {
            "theme": branding.THEME,
            "logo": branding.LOGO,
            "header": branding.HEADER_LINE,
            "tagline": branding.TAGLINE,
        }
    )
    env["PYTHON"] = sys.executable
    try:
        result = subprocess.run(["node", "--import", "tsx", "src/intro.tsx"], cwd=TUI_DIR, env=env)
    except OSError:
        return 1
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()
    return result.returncode


def _run_textual_tui(no_motion: bool = False) -> int:
    try:
        from chai_corner.tui import run
    except ImportError:
        print("The Textual TUI requires the optional extra: pip install '.[tui]'")
        return 1
    run(no_motion=no_motion)
    return 0


def _run_ink_tui() -> int:
    if not _node_available():
        return run_cli()
    node_modules = os.path.join(TUI_DIR, "node_modules")
    if not os.path.isdir(node_modules):
        print("Setting up the interactive TUI (first run)...")
        install = subprocess.run(["npm", "install"], cwd=TUI_DIR)
        if install.returncode != 0:
            print("TUI setup failed, falling back to classic CLI.\n")
            return run_cli()
    result = subprocess.run(["npx", "tsx", "src/index.tsx"], cwd=TUI_DIR)
    return result.returncode


def _usage() -> str:
    return "\n".join(
        [
            "Usage: python3 refund.py [option]",
            "  (default)      React Ink intro -> Textual welcome -> refund application",
            "  --tui          Launch Textual app directly",
            "  --ink          Launch the classic React Ink TUI",
            "  --plain, --cli Launch the plain CLI",
            "  --no-intro     Skip the React Ink intro animation",
            "  --no-motion    Skip all animation",
            "  -h, --help     Show this help",
        ]
    )


def main() -> int:
    args = set(sys.argv[1:])
    if "--help" in args or "-h" in args:
        print(_usage())
        return 0
    if "--plain" in args or "--cli" in args:
        return run_cli()
    if "--ink" in args:
        return _run_ink_tui()
    no_motion = "--no-motion" in args
    if "--tui" in args:
        if not _textual_available():
            print("The Textual TUI requires the optional extra: pip install '.[tui]'\n")
            return run_cli()
        return _run_textual_tui(no_motion=no_motion)
    if not sys.stdout.isatty() or not _textual_available():
        return run_cli()
    if _intro_should_run(args):
        code = _run_intro()
        if code == 130:
            return 130
    return _run_textual_tui(no_motion=no_motion)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print()
        print(_style("Goodbye.", CYAN))
        raise SystemExit(130)
