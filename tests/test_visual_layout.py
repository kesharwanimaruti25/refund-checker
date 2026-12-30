from __future__ import annotations

import unittest

from rich.cells import cell_len
from textual.widgets import Static

from chai_corner.components import HERO_ART, QUESTION_ART
from chai_corner.tui import RefundApp


class VisualArtTests(unittest.TestCase):
    def test_welcome_art_has_two_recognizable_cups_at_terminal_size(self) -> None:
        art = "\n".join(HERO_ART)
        self.assertEqual(len(HERO_ART), 8)
        self.assertTrue(all(cell_len(line) <= 52 for line in HERO_ART))
        self.assertEqual(art.count("╭────────╮"), 2)
        self.assertEqual(art.count("│~~~~~~~~│"), 2)
        self.assertEqual(art.count("╭─╮"), 2)
        self.assertIn("✦", art)
        self.assertIn("╰──────╯", art)

    def test_question_art_remains_a_cup_not_a_fragment(self) -> None:
        art = "\n".join(QUESTION_ART)
        self.assertIn("╭────────╮", art)
        self.assertIn("│~~~~~~~~│", art)
        self.assertIn("╰──────╯", art)


class VisualLayoutTests(unittest.IsolatedAsyncioTestCase):
    async def test_welcome_hero_and_logo_are_centered_at_minimum_size(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(80, 24)) as pilot:
            hero = pilot.app.query_one("#hero-art", Static)
            logo = pilot.app.query_one("#logo", Static)
            keybar = pilot.app.query_one("#keybar", Static)
            hint = pilot.app.query_one("#start-hint", Static)
            self.assertEqual(hero.region.x, (80 - hero.region.width) // 2)
            self.assertEqual(logo.region.x, (80 - logo.region.width) // 2)
            self.assertLess(hint.region.y, keybar.region.y)
            self.assertEqual(keybar.region.height, 1)

    async def test_narrow_question_stacks_and_keybar_does_not_wrap(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(60, 24)) as pilot:
            await pilot.press("enter", "3", "enter", "y")
            main = pilot.app.query_one("#question-main")
            keybar = pilot.app.query_one("#keybar", Static)
            self.assertTrue(main.has_class("narrow"))
            self.assertEqual(keybar.region.height, 1)
            self.assertIn("Ctrl+C quit", str(keybar.content))
            self.assertGreater(pilot.app.query_one("#question-slip").region.y, main.region.y)

    async def test_resize_switches_between_stacked_and_side_by_side(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(80, 24)) as pilot:
            await pilot.press("enter", "3", "enter")
            main = pilot.app.query_one("#question-main")
            self.assertFalse(main.has_class("narrow"))
            await pilot.resize_terminal(60, 24)
            await pilot.pause()
            self.assertTrue(main.has_class("narrow"))
            self.assertEqual(pilot.app.query_one("#keybar", Static).region.height, 1)
            await pilot.resize_terminal(80, 24)
            await pilot.pause()
            self.assertFalse(main.has_class("narrow"))
            self.assertEqual(pilot.app.query_one("#keybar", Static).region.height, 1)

    async def test_compact_welcome_keeps_start_prompt_visible(self) -> None:
        async with RefundApp(no_motion=True).run_test(size=(60, 20)) as pilot:
            self.assertTrue(pilot.app.query_one("#welcome-view").has_class("compact"))
            self.assertFalse(pilot.app.query_one("#hero-art", Static).display)
            hint = pilot.app.query_one("#start-hint", Static)
            keybar = pilot.app.query_one("#keybar", Static)
            self.assertTrue(hint.display)
            self.assertLess(hint.region.y, keybar.region.y)


if __name__ == "__main__":
    unittest.main()
