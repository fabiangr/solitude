"""take_sequence auf leerem Stapel liefert eine leere Liste."""
import unittest

from helpers import fresh_game


class TestEmptyPileYieldsEmpty(unittest.TestCase):
    def test_empty_pile_yields_empty(self):
        game = fresh_game()

        self.assertEqual(game.take_sequence(game.tableau[0], None), [])


if __name__ == "__main__":
    unittest.main()
