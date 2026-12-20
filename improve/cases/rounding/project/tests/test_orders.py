import unittest

from boxoffice.orders import order_total


class Orders(unittest.TestCase):
    def test_cash_is_rounded(self):
        self.assertEqual(order_total([1251, 1252]), 2505)

    def test_card_is_exact(self):
        self.assertEqual(order_total([1251, 1252], cash=False), 2503)
