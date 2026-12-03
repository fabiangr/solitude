"""Aus dem Ablagestapel ist nur die oberste Karte aufnehmbar."""
import unittest

from helpers import card, fresh_game


class TestWasteOnlyTop(unittest.TestCase):
    def test_waste_only_top(self):
        game = fresh_game()
        waste = [card("♠", "2"), card("♥", "5")]
        game.waste.extend(waste)

        self.assertEqual(game.take_sequence(game.waste, waste[0]), [])
        self.assertEqual(
            game.take_sequence(game.waste, game.waste.top()),
            [game.waste.top()],
        )


if __name__ == "__main__":
    unittest.main()
