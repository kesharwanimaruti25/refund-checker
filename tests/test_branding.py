from __future__ import annotations

import json
import unittest
from pathlib import Path

from chai_corner import branding

EXPECTED_LOGO = r"""     ) ) )
    ( ( (
   .-------.
   \~~~~~~~/    C H A I   C O R N E R
    \| | |/     -----------------------
     \___/      Cafe refund desk"""


class BrandingTests(unittest.TestCase):
    def test_logo_raw_string_spacing(self) -> None:
        self.assertEqual(branding.LOGO, EXPECTED_LOGO)

    def test_theme_single_source(self) -> None:
        theme_file = Path(branding.__file__).with_name("theme.json")
        self.assertEqual(json.loads(theme_file.read_text(encoding="utf-8")), branding.THEME)
        self.assertEqual(
            branding.THEME,
            {
                "background": "#1F1714",
                "text": "#EBDCC3",
                "brand": "#C98B5B",
                "muted": "#A89A8C",
                "pass": "#8FBF7F",
                "fail": "#E5675C",
                "manager": "#E9B44C",
            },
        )

    def test_header_and_tagline(self) -> None:
        self.assertEqual(branding.HEADER_LINE, r"\~/ Chai Corner - Refund desk")
        self.assertEqual(branding.TAGLINE, "one cup, one cheer")


if __name__ == "__main__":
    unittest.main()
