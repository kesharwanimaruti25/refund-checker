from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Center, Horizontal, Vertical, VerticalScroll
from textual.events import Resize
from textual.filter import Monochrome, NoColor
from textual.widgets import Input, Static

from .branding import HEADER_LINE, LOGO, TAGLINE, THEME
from .components import (
    colorize,
    decision_seal,
    facet_progress,
    hero_art,
    question_art,
    receipt_row,
    result_art,
    section_kicker,
)
from .models import Decision, PaymentMethod, RefundRequest, RefundResult, RuleCheck, RuleStatus
from .rules import MANAGER_APPROVAL_THRESHOLD, MAX_REFUND_DAYS, check_rules, evaluate_refund

STEAM_FRAMES = (
    "    ~  ~  ~   ",
    "   ~  ~  ~    ",
    "  ~  ~  ~     ",
    "   ~  ~  ~    ",
)

PURCHASE_DATE = date(2026, 1, 1)
AMOUNT_QUANTUM = Decimal("0.01")

BILL_OPTIONS = (("Yes - bill is present", True), ("No - no bill", False))
OPENED_OPTIONS = (("No - package is unopened", False), ("Yes - package is opened", True))
PAYMENT_OPTIONS = (("Cash", PaymentMethod.CASH), ("UPI", PaymentMethod.UPI))

QUESTIONS = (
    ("How many days ago was the purchase?", "Rule 1: within 7 days (day 7 passes)."),
    ("Does the customer have the bill?", "Rule 2: a bill is required."),
    ("Is the food/drink package opened?", "Rule 3: opened gets no refund."),
    ("What is the refund amount (INR)?", "Rule 4: up to INR 500 is approved."),
    ("How did the customer pay?", "Same way the customer paid."),
)

def _css() -> str:
    t = THEME
    return f"""
$background: {t["background"]};
$text: {t["text"]};
$brand: {t["brand"]};
$muted: {t["muted"]};
$pass: {t["pass"]};
$fail: {t["fail"]};
$manager: {t["manager"]};

Screen {{
    background: $background;
    color: $text;
}}

#topbar {{
    height: 1;
    padding: 0 1;
}}

#topbar-left {{
    width: 1fr;
    color: $muted;
}}

#topbar-right {{
    width: 1fr;
    text-align: right;
    color: $brand;
}}

#body {{
    height: 1fr;
    scrollbar-color: $brand;
    scrollbar-color-hover: $text;
    scrollbar-color-active: $text;
    scrollbar-background: $background;
    scrollbar-background-hover: $background;
    scrollbar-background-active: $background;
}}

#welcome-view {{
    height: 100%;
    align: center middle;
}}

#welcome-folio {{
    color: $brand;
    text-align: center;
    width: 52;
    height: 1;
}}

#hero-art {{
    width: 52;
    height: 8;
    text-align: left;
}}

#steam {{
    color: $muted;
    height: 1;
    width: 52;
    text-align: center;
}}

#logo {{
    color: $brand;
    text-style: bold;
    width: 42;
    height: 6;
}}

#tagline {{
    color: $muted;
    margin-top: 1;
    text-align: center;
}}

#start-hint {{
    color: $text;
    margin-top: 1;
    text-align: center;
}}

#welcome-rule {{
    color: $muted;
    text-align: center;
    width: 52;
    height: 1;
}}

#welcome-view.compact #welcome-folio,
#welcome-view.compact #hero-art,
#welcome-view.compact #steam,
#welcome-view.compact #welcome-rule {{
    display: none;
}}

.main-row {{
    height: 100%;
    padding: 0 1;
}}

.main-row.narrow {{
    layout: vertical;
    height: auto;
}}

.panel {{
    width: 1fr;
    height: 100%;
    border: round $muted;
    padding: 0 1;
}}

.panel-right {{
    border: round $brand;
}}

.main-row.narrow .panel {{
    width: 100%;
    height: auto;
}}

.panel-foot {{
    dock: bottom;
    height: 1;
    color: $muted;
}}

.main-row.narrow .panel-foot {{
    display: none;
}}

.title {{
    color: $text;
    text-style: bold;
    margin-top: 1;
}}

.hint {{
    color: $muted;
    margin-bottom: 1;
}}

.error {{
    color: $fail;
    height: auto;
}}

#question-folio, #result-folio {{
    color: $brand;
    margin-top: 1;
    height: 1;
}}

#step-progress {{
    color: $muted;
    height: 1;
}}

#question-art {{
    height: 5;
    color: $brand;
    margin-top: 1;
}}

.result-art {{
    height: 2;
    color: $brand;
    margin-top: 1;
}}

#input-kicker {{
    color: $brand;
    height: 1;
}}

#choice-options {{
    margin-top: 1;
    color: $text;
}}

#days-input, #amount-input {{
    border: none;
    padding: 0;
    color: $text;
    background: $background;
}}

#days-input:focus, #amount-input:focus {{
    border: none;
    text-style: bold;
    background: $background;
}}

.stamp {{
    color: $brand;
    text-style: bold;
    margin-top: 1;
}}

.slip {{
    margin-top: 1;
}}

#keybar {{
    height: auto;
    padding: 0 1;
    color: $brand;
}}
"""


@dataclass
class WizardState:
    days: int | None = None
    has_bill: bool | None = None
    is_opened: bool | None = None
    amount: Decimal | None = None
    payment_method: PaymentMethod | None = None
    step: int = 0
    selected: int = 0
    draft_days: str = ""
    draft_amount: str = ""
    error: str = ""
    decision: Decision | None = None
    result: RefundResult | None = None
    editing: bool = False
    purchase_date: date = field(default_factory=lambda: PURCHASE_DATE)

    def refund_date(self) -> date:
        return self.purchase_date + timedelta(days=self.days or 0)

    def checks(self) -> tuple[RuleCheck, ...]:
        return check_rules(
            days_since_purchase=self.days,
            has_bill=self.has_bill,
            is_opened=self.is_opened,
            amount=self.amount,
            decision=self.decision,
        )

    def draft_checks(self) -> tuple[RuleCheck, ...]:
        days = self.days
        amount = self.amount
        if self.step == 0 and self.draft_days.strip():
            try:
                parsed = int(self.draft_days.strip())
                if parsed >= 0:
                    days = parsed
            except ValueError:
                pass
        if self.step == 3 and self.draft_amount.strip():
            raw = self.draft_amount.strip().replace(",", "").replace("₹", "")
            try:
                parsed_amount = Decimal(raw)
                if parsed_amount > Decimal("0.00"):
                    amount = parsed_amount.quantize(AMOUNT_QUANTUM, rounding=ROUND_HALF_UP)
            except (InvalidOperation, ValueError):
                pass
        return check_rules(
            days_since_purchase=days,
            has_bill=self.has_bill,
            is_opened=self.is_opened,
            amount=amount,
            decision=self.decision,
        )

    def clear_from(self, step: int) -> None:
        self.error = ""
        self.decision = None
        self.result = None
        if step <= 0:
            self.days = None
            self.draft_days = ""
        if step <= 1:
            self.has_bill = None
        if step <= 2:
            self.is_opened = None
        if step <= 3:
            self.amount = None
            self.draft_amount = ""
        if step <= 4:
            self.payment_method = None

    def reset(self) -> None:
        self.days = None
        self.has_bill = None
        self.is_opened = None
        self.amount = None
        self.payment_method = None
        self.step = 0
        self.selected = 0
        self.draft_days = ""
        self.draft_amount = ""
        self.error = ""
        self.decision = None
        self.result = None
        self.editing = False


def _colored(text: str, role: str, use_color: bool) -> str:
    return colorize(text, role, use_color)


def _header_line(page: str, use_color: bool) -> tuple[str, str]:
    return _colored(HEADER_LINE, "muted", use_color), _colored(page, "brand", use_color)


def _key_line(phase: str, step: int, use_color: bool, width: int = 80) -> str:
    if phase == "welcome":
        keys = "Enter start   Ctrl+C quit"
    elif phase == "result":
        keys = "N new check   E edit answers   Ctrl+C quit"
    elif step == 0:
        keys = "Enter next   Esc back   Ctrl+C quit"
    elif step in (1, 2):
        keys = "Up/Down choose   Enter confirm   y/n   Esc back   Ctrl+C quit"
    elif step == 3:
        keys = "Enter next   Esc back   Ctrl+C quit"
    else:
        keys = "Up/Down choose   Enter confirm   Esc back   Ctrl+C quit"
    if width < 80:
        if phase == "result":
            keys = "N new   E edit   Ctrl+C quit"
        elif phase == "question" and step in (1, 2):
            keys = "↑↓ choose  Enter confirm  y/n  Esc back  Ctrl+C quit"
        elif phase == "question" and step == 4:
            keys = "↑↓ choose  Enter confirm  Esc back  Ctrl+C quit"
        elif phase == "question":
            keys = "Enter next  Esc back  Ctrl+C quit"
    if width < 48:
        if phase == "question" and step in (1, 2):
            keys = "↑↓  Enter  y/n  Esc  Ctrl+C"
        elif phase == "question" and step == 4:
            keys = "↑↓  Enter  Esc  Ctrl+C"
        elif phase == "question":
            keys = "Enter  Esc  Ctrl+C"
        elif phase == "result":
            keys = "N new  E edit  Ctrl+C"
    return _colored(keys, "brand", use_color)


def _render_slip(checks: tuple[RuleCheck, ...], days: int | None, amount: Decimal | None, use_color: bool) -> str:
    sep = "╱─────────────────────────────"
    lines = [
        _colored("CHAI CORNER   /   REFUND NOTE", "brand", use_color),
        _colored(sep, "muted", use_color),
    ]
    for check in checks:
        lines.append(receipt_row(check.label, check.status, use_color))
    lines.append(_colored(sep, "muted", use_color))
    amount_text = f"INR {amount}" if amount is not None else "INR pending"
    days_text = f"{days} day{'s' if days != 1 else ''}" if days is not None else "days pending"
    lines.append(f"{amount_text}{' ' * max(1, 32 - len(amount_text) - len(days_text))}{days_text}")
    lines.append(_colored("·  ONE CUP, ONE CHEER", "muted", use_color))
    return "\n".join(lines)


def _failure_bullet(check: RuleCheck) -> str:
    if check.number == 1:
        return f"- Purchase was {check.detail.split()[2]} days ago (limit {MAX_REFUND_DAYS} days)"
    if check.number == 2:
        return "- A bill is required"
    return "- The package was opened"


class ResponsiveBody(VerticalScroll):
    def on_resize(self, event: Resize) -> None:
        self.app.call_later(self.app.on_resize)


class RefundApp(App[None]):
    CSS = _css()
    TITLE = "Chai Corner - Refund desk"
    enable_command_palette = False
    BINDINGS = [Binding("ctrl+c", "quit", "Quit", priority=True)]

    def __init__(self, *, no_motion: bool = False, driver_class: type | None = None) -> None:
        self.use_color = os.environ.get("NO_COLOR") is None
        self.no_motion = no_motion
        self.state = WizardState()
        self.phase = "welcome"
        self._steam_frame = 0
        self._steam_interval: object | None = None
        super().__init__(driver_class=driver_class)
        if not self.use_color:
            self._filters = [NoColor() if isinstance(item, Monochrome) else item for item in self._filters]

    def compose(self) -> ComposeResult:
        with Horizontal(id="topbar"):
            yield Static("", id="topbar-left")
            yield Static("", id="topbar-right")
        with ResponsiveBody(id="body"):
            with Vertical(id="welcome-view"):
                with Center():
                    yield Static(section_kicker("chai corner  /  refund desk", use_color=self.use_color), id="welcome-folio")
                with Center():
                    yield Static(hero_art(self.use_color), id="hero-art")
                with Center():
                    yield Static(STEAM_FRAMES[-1], id="steam")
                with Center():
                    yield Static(LOGO, id="logo")
                with Center():
                    yield Static("────────────────────────────────────────", id="welcome-rule")
                yield Static(TAGLINE, id="tagline")
                yield Static("Press Enter to start", id="start-hint")
            with Horizontal(id="question-main", classes="main-row"):
                with Vertical(classes="panel"):
                    yield Static("", id="question-folio")
                    yield Static("", id="step-progress")
                    yield Static(question_art(self.use_color), id="question-art")
                    yield Static("", id="question-title", classes="title")
                    yield Static("", id="question-hint", classes="hint")
                    yield Static("", id="input-kicker")
                    yield Input(placeholder="e.g. 3", id="days-input")
                    yield Static("", id="choice-options")
                    yield Input(placeholder="e.g. 499.00", id="amount-input")
                    yield Static("", id="question-error", classes="error")
                    yield Static("╱╲  CHAI CORNER  ·  ONE CUP", classes="panel-foot")
                with Vertical(classes="panel panel-right"):
                    yield Static("", id="question-slip", classes="slip")
                    yield Static("◆  REFUND DESK   ·   EST. 01", classes="panel-foot")
            with Horizontal(id="result-main", classes="main-row"):
                with Vertical(classes="panel"):
                    yield Static(section_kicker("decision note", use_color=self.use_color), id="result-folio")
                    yield Static(result_art(self.use_color), id="result-art", classes="result-art")
                    yield Static("", id="decision-body", classes="stamp")
                    yield Static("╱╲  CHAI CORNER  ·  ONE CUP", classes="panel-foot")
                with Vertical(classes="panel panel-right"):
                    yield Static("", id="result-slip", classes="slip")
                    yield Static("◆  REFUND DESK   ·   EST. 01", classes="panel-foot")
        yield Static("", id="keybar")

    def on_mount(self) -> None:
        self.render_phase()
        if not self.no_motion:
            self._steam_interval = self.set_interval(0.5, self._tick_steam)
            self.set_timer(2.0, self._stop_steam)

    def on_resize(self) -> None:
        narrow = self.size.width < 80
        compact = self.size.width < 60 or self.size.height < 24
        for selector in ("#question-main", "#result-main"):
            if self.query(selector):
                self.query_one(selector, Horizontal).set_class(narrow, "narrow")
        if self.query("#welcome-view"):
            self.query_one("#welcome-view").set_class(compact, "compact")
        if self.query("#keybar"):
            self.query_one("#keybar", Static).update(
                _key_line(self.phase, self.state.step, self.use_color, self.size.width)
            )

    def _tick_steam(self) -> None:
        if self.phase != "welcome":
            return
        self._steam_frame = (self._steam_frame + 1) % len(STEAM_FRAMES)
        self.query_one("#steam", Static).update(STEAM_FRAMES[self._steam_frame])

    def _stop_steam(self) -> None:
        if self._steam_interval is not None:
            self._steam_interval.stop()  # type: ignore[attr-defined]
            self._steam_interval = None
        self.query_one("#steam", Static).update(STEAM_FRAMES[-1])

    def render_phase(self) -> None:
        page = {"welcome": "Welcome", "question": "Refund check", "result": "Result"}[self.phase]
        left, right = _header_line(page, self.use_color)
        self.query_one("#topbar-left", Static).update(left)
        self.query_one("#topbar-right", Static).update(right)
        self.query_one("#keybar", Static).update(
            _key_line(self.phase, self.state.step, self.use_color, self.size.width)
        )
        self.query_one("#welcome-view").display = self.phase == "welcome"
        self.query_one("#question-main").display = self.phase == "question"
        self.query_one("#result-main").display = self.phase == "result"
        narrow = self.size.width < 80
        compact = self.size.width < 60 or self.size.height < 24
        self.query_one("#question-main", Horizontal).set_class(narrow, "narrow")
        self.query_one("#result-main", Horizontal).set_class(narrow, "narrow")
        self.query_one("#welcome-view").set_class(compact, "compact")
        if self.phase == "question":
            self.render_step()
        elif self.phase == "result":
            self.render_result()

    def options(self) -> tuple[tuple[str, object], ...]:
        step = self.state.step
        if step == 1:
            return BILL_OPTIONS
        if step == 2:
            return OPENED_OPTIONS
        return PAYMENT_OPTIONS

    def render_step(self) -> None:
        state = self.state
        title, hint = QUESTIONS[state.step]
        self.query_one("#question-folio", Static).update(
            section_kicker("refund check", state.step + 1, self.use_color)
        )
        self.query_one("#step-progress", Static).update(
            facet_progress(state.step, payment=state.step == 4, use_color=self.use_color)
        )
        self.query_one("#question-title", Static).update(title)
        self.query_one("#question-hint", Static).update(hint)
        self.query_one("#input-kicker", Static).update(
            _colored("▸  CHOOSE AN OPTION" if state.step in (1, 2, 4) else "▸  TYPE AN ANSWER", "brand", self.use_color)
        )
        self.query_one("#question-error", Static).update(
            _colored(f"! {state.error}", "fail", self.use_color) if state.error else ""
        )

        is_days = state.step == 0
        is_amount = state.step == 3
        is_choice = state.step in (1, 2, 4)
        days_input = self.query_one("#days-input", Input)
        amount_input = self.query_one("#amount-input", Input)
        choices = self.query_one("#choice-options", Static)
        days_input.display = is_days
        amount_input.display = is_amount
        choices.display = is_choice

        if is_days:
            days_input.value = state.draft_days
            days_input.focus()
        elif is_amount:
            amount_input.value = state.draft_amount
            amount_input.focus()
        elif is_choice:
            self.render_options()

        self.render_slip(state.draft_checks() if state.error else state.checks(), "question-slip")

    def render_options(self) -> None:
        lines = []
        for index, (label, _) in enumerate(self.options()):
            marker = "▸" if index == self.state.selected else "·"
            text = f"{marker} {label}"
            lines.append(_colored(text, "brand", self.use_color) if index == self.state.selected else text)
        self.query_one("#choice-options", Static).update("\n".join(lines))

    def render_slip(self, checks: tuple[RuleCheck, ...], widget_id: str) -> None:
        state = self.state
        slip = _render_slip(checks, state.days, state.amount, self.use_color)
        self.query_one(f"#{widget_id}", Static).update(slip)

    def render_result(self) -> None:
        state = self.state
        result = state.result
        assert result is not None
        self.render_slip(state.checks(), "result-slip")
        lines = [decision_seal(result.decision, self.use_color)]
        if result.decision is Decision.REJECT:
            failures = [check for check in state.checks() if check.status is RuleStatus.FAIL]
            count = len(failures)
            lines.append("")
            lines.append(f"{count} rule{'s' if count != 1 else ''} failed:")
            lines.extend(_failure_bullet(check) for check in failures)
        elif result.decision is Decision.ASK_MANAGER:
            lines.append("")
            lines.append(_colored("Ask the manager for the refund", "manager", self.use_color))
            lines.append(f"Amount is above INR {MANAGER_APPROVAL_THRESHOLD}")
        else:
            lines.append("")
            lines.append(_colored("Refund approved", "pass", self.use_color))
            if result.payment_method is not None:
                lines.append(f"Refund via: {result.payment_method.value.upper()}")
                lines.append("Same method as original payment")
        self.query_one("#decision-body", Static).update("\n".join(lines))

    def _set_error(self, message: str) -> None:
        self.state.error = message
        self.query_one("#question-error", Static).update(_colored(f"! {message}", "fail", self.use_color))
        self.render_slip(self.state.draft_checks(), "question-slip")

    def on_input_changed(self, event: Input.Changed) -> None:
        state = self.state
        if event.input.id == "days-input":
            state.draft_days = event.value
        elif event.input.id == "amount-input":
            state.draft_amount = event.value
        state.error = ""
        self.query_one("#question-error", Static).update("")
        self.render_slip(state.draft_checks(), "question-slip")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "days-input":
            self._submit_days(event.value)
        elif event.input.id == "amount-input":
            self._submit_amount(event.value)

    def _submit_days(self, raw: str) -> None:
        state = self.state
        text = raw.strip()
        state.draft_days = raw
        if not text:
            self._set_error("Enter a number of days (0 or more).")
            return
        try:
            days = int(text)
        except ValueError:
            self._set_error("Enter a whole number (e.g. 0, 3, 7).")
            return
        if days < 0:
            self._set_error("Days cannot be negative.")
            return
        state.days = days
        state.error = ""
        self._advance()

    def _submit_amount(self, raw: str) -> None:
        state = self.state
        text = raw.strip().replace(",", "").replace("₹", "")
        state.draft_amount = raw
        if not text:
            self._set_error("Enter an amount in INR (e.g. 250 or 500.00).")
            return
        try:
            amount = Decimal(text)
        except (InvalidOperation, ValueError):
            self._set_error("Enter a numeric amount (e.g. 250 or 500.00).")
            return
        if not amount.is_finite() or amount <= Decimal("0.00"):
            self._set_error("Amount must be greater than 0.")
            return
        state.amount = amount.quantize(AMOUNT_QUANTUM, rounding=ROUND_HALF_UP)
        state.error = ""
        decision = evaluate_refund(self._request(), refund_date=state.refund_date()).decision
        state.decision = decision
        if decision is Decision.APPROVE:
            self._advance()
        else:
            self._show_result()

    def _request(self, payment_method: PaymentMethod | None = None) -> RefundRequest:
        state = self.state
        assert state.days is not None and state.amount is not None
        return RefundRequest(
            purchase_date=state.purchase_date,
            has_bill=bool(state.has_bill),
            is_opened=bool(state.is_opened),
            amount=state.amount,
            payment_method=payment_method,
        )

    def _commit_choice(self) -> None:
        state = self.state
        _, value = self.options()[state.selected]
        if state.step == 1:
            state.has_bill = bool(value)
        elif state.step == 2:
            state.is_opened = bool(value)
        elif state.step == 4:
            state.payment_method = value  # type: ignore[assignment]
            state.error = ""
            self._show_result()
            return
        state.error = ""
        self._advance()

    def _advance(self) -> None:
        self.state.step += 1
        self.state.selected = 0
        self.state.error = ""
        self.render_step()
        self.query_one("#keybar", Static).update(
            _key_line("question", self.state.step, self.use_color, self.size.width)
        )

    def _go_back(self) -> None:
        state = self.state
        if state.step == 0:
            self.phase = "welcome"
            self.render_phase()
            return
        state.step -= 1
        state.selected = 0
        state.clear_from(state.step + 1)
        self.render_step()
        self.query_one("#keybar", Static).update(
            _key_line("question", state.step, self.use_color, self.size.width)
        )

    def _show_result(self) -> None:
        state = self.state
        method = state.payment_method if state.decision is Decision.APPROVE else None
        result = evaluate_refund(self._request(method), refund_date=state.refund_date())
        state.result = result
        state.decision = result.decision
        self.phase = "result"
        self.render_phase()

    def on_key(self, event) -> None:
        state = self.state
        if self.phase == "welcome":
            if event.key == "enter":
                event.stop()
                state.reset()
                self.phase = "question"
                self.render_phase()
            return
        if self.phase == "result":
            if event.key == "n":
                event.stop()
                state.reset()
                self.phase = "question"
                self.render_phase()
            elif event.key == "e":
                event.stop()
                state.editing = True
                state.step = 0
                state.selected = 0
                state.error = ""
                state.draft_days = str(state.days) if state.days is not None else ""
                state.draft_amount = str(state.amount) if state.amount is not None else ""
                state.decision = None
                state.result = None
                self.phase = "question"
                self.render_phase()
            return
        if event.key == "escape":
            event.stop()
            self._go_back()
            return
        if state.step in (1, 2, 4):
            if event.key == "up":
                event.stop()
                state.selected = (state.selected - 1) % len(self.options())
                self.render_options()
                return
            if event.key == "down":
                event.stop()
                state.selected = (state.selected + 1) % len(self.options())
                self.render_options()
                return
            if event.key == "enter":
                event.stop()
                self._commit_choice()
                return
        if state.step in (1, 2) and event.key in ("y", "n"):
            event.stop()
            if state.step == 1:
                state.selected = 0 if event.key == "y" else 1
            else:
                state.selected = 1 if event.key == "y" else 0
            self._commit_choice()


def run(no_motion: bool = False) -> None:
    RefundApp(no_motion=no_motion).run()


if __name__ == "__main__":
    run(no_motion="--no-motion" in os.sys.argv[1:])
