"""Pure terminal artwork shared by the Textual refund screens."""

from __future__ import annotations

from .branding import THEME
from .models import Decision, RuleStatus


HERO_ART = (
    "                   )  (       )  (",
    "                   (  )       (  )",
    "                ╭────────╮✦╭────────╮",
    "             ╭─╮│~~~~~~~~│ │~~~~~~~~│╭─╮",
    "             │ ││   ╱╲   │ │   ╲╱   ││ │",
    "             ╰─╯╲        ╱ ╲        ╱╰─╯",
    "                 ╰──────╯   ╰──────╯",
    "                ────────── ──────────",
)

QUESTION_ART = (
    "       )  (",
    "    ╭────────╮",
    " ╭─╮│~~~~~~~~│",
    " │ │╲        ╱",
    " ╰─╯ ╰──────╯",
)


def colorize(text: str, role: str, use_color: bool) -> str:
    if not use_color:
        return text
    return f"[{THEME[role]}]{text}[/]"


def hero_art(use_color: bool) -> str:
    if not use_color:
        return "\n".join(HERO_ART)
    lines = []
    for index, line in enumerate(HERO_ART):
        parts = []
        previous = ""
        run = ""
        for ch in line:
            if ch in "~✦":
                role = "manager"
            elif ch in "()":
                role = "brand"
            elif ch in "╱╲" and index == 4:
                role = "brand"
            elif ch in "╱╲│╭╮╰╯─":
                role = "text"
            else:
                role = "muted"
            if role != previous and run:
                parts.append(colorize(run, previous, True))
                run = ""
            run += ch
            previous = role
        if run:
            parts.append(colorize(run, previous, True))
        lines.append("".join(parts))
    return "\n".join(lines)


def section_kicker(label: str, index: int | None = None, use_color: bool = True) -> str:
    folio = f"  /  {index:02d}" if index is not None else ""
    return colorize(f"◆  {label.upper()}{folio}", "brand", use_color)


def question_art(use_color: bool) -> str:
    return "\n".join(colorize(line, "brand" if i in (0, 2) else "text", use_color) for i, line in enumerate(QUESTION_ART))


def result_art(use_color: bool) -> str:
    return "\n".join((colorize("ONE CUP, ONE CHEER", "muted", use_color), colorize("────────────────────────", "muted", use_color)))


def facet_progress(step: int, *, payment: bool = False, use_color: bool = True) -> str:
    marks = "".join("◆" if i < min(step, 4) else "◇" for i in range(4))
    label = f"{min(step + 1, 4):02d}  {marks}  ·  RULES 01—04"
    if payment:
        label = f"05  ◆◆◆◆  ◈  PAYMENT METHOD"
    return colorize(label, "muted", use_color)


def status_badge(status: RuleStatus, use_color: bool) -> str:
    badges = {
        RuleStatus.PASS: ("◆ PASS", "pass"),
        RuleStatus.FAIL: ("╳ FAIL", "fail"),
        RuleStatus.MANAGER: ("◈ MANAGER", "manager"),
        RuleStatus.OVER_500: ("▲ OVER 500", "manager"),
        RuleStatus.PENDING: ("· PENDING", "muted"),
    }
    text, role = badges[status]
    return colorize(text, role, use_color)


def receipt_row(label: str, status: RuleStatus, use_color: bool, width: int = 32) -> str:
    bare_badge = status_badge(status, False)
    space = max(1, width - len(label) - len(bare_badge))
    return f"{label}{' ' * space}{status_badge(status, use_color)}"


def decision_seal(decision: Decision, use_color: bool) -> str:
    designs = {
        Decision.APPROVE: (
            "     ╱╲  ╱╲  ╱╲",
            "  ╭─╱──╲╱──╲╱──╲─╮",
            "  │  ◆  APPROVED  ◆  │",
            "  ╰──────╲╱───────╯",
        ),
        Decision.ASK_MANAGER: (
            "    ◇    ◈    ◇",
            "  ╱╱╱╱╱╱╱╱╱╱╱╱╱╱╱╱╱",
            "  ◈  ASK MANAGER  ◈",
            "  ╲╲╲╲╲╲╲╲╲╲╲╲╲╲╲╲╲",
        ),
        Decision.REJECT: (
            "  ╲     ╱╲     ╱",
            "   ╲  ╱  ╲  ╱",
            "  ╳   REJECTED   ╳",
            "   ╱  ╲  ╱  ╲",
            "  ╱     ╲╱     ╲",
        ),
    }
    role = {
        Decision.APPROVE: "pass",
        Decision.ASK_MANAGER: "manager",
        Decision.REJECT: "fail",
    }[decision]
    return "\n".join(colorize(line, role, use_color) for line in designs[decision])
