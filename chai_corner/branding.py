from __future__ import annotations

import json
from pathlib import Path

THEME: dict[str, str] = json.loads((Path(__file__).resolve().parent / "theme.json").read_text(encoding="utf-8"))

LOGO = r"""     ) ) )
    ( ( (
   .-------.
   \~~~~~~~/    C H A I   C O R N E R
    \| | |/     -----------------------
     \___/      Cafe refund desk"""

HEADER_LINE = r"\~/ Chai Corner - Refund desk"
TAGLINE = "one cup, one cheer"

__all__ = ["THEME", "LOGO", "HEADER_LINE", "TAGLINE"]

if __name__ == "__main__":
    print(json.dumps({"theme": THEME, "logo": LOGO, "header": HEADER_LINE, "tagline": TAGLINE}))
