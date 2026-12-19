import unittest

from morphogenesis.variational.extrapolation import (
    richardson,
    observed_order,
    extrapolation_table,
)


class TestExtrapolation(unittest.TestCase):

    def test_second_order_elimination(self):
        exact = 7.0

        coarse = exact + 3 / 16**2
        fine = exact + 3 / 32**2

        self.assertAlmostEqual(
            richardson(coarse, fine),
            exact,
            places=12,
        )

    def test_observed_order(self):
        self.assertAlmostEqual(
            observed_order(0.04, 0.01),
            2.0,
            places=12,
        )

    def test_multiple_orders(self):
        exact = 5.0

        values = [
            exact + 2/n**2 + 3/n**4
            for n in (8, 16, 32)
        ]

        table = extrapolation_table(values)

        self.assertAlmostEqual(
            table[-1][0],
            exact,
            places=12,
        )


if __name__ == "__main__":
    unittest.main()
