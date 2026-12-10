import unittest
from datetime import date
from decimal import Decimal

from app import pricing


class PricingTests(unittest.TestCase):
    def test_previous_month_range_for_june(self):
        start, end = pricing.get_previous_month_range(date(2027, 6, 1))
        self.assertEqual(start, date(2027, 5, 1))
        self.assertEqual(end, date(2027, 5, 31))

    def test_previous_month_range_for_january(self):
        start, end = pricing.get_previous_month_range(date(2027, 1, 15))
        self.assertEqual(start, date(2026, 12, 1))
        self.assertEqual(end, date(2026, 12, 31))

    def test_base_price_when_ordered_last_month(self):
        self.assertEqual(pricing.calculate_final_price(3490, True), Decimal("3490.00"))

    def test_discount_when_not_ordered(self):
        self.assertEqual(pricing.calculate_final_price(4750, False), Decimal("3562.50"))
        self.assertEqual(pricing.calculate_final_price(1320, False), Decimal("990.00"))

    def test_rounding_to_kopecks(self):
        self.assertEqual(pricing.calculate_final_price(1001, False), Decimal("750.75"))
        self.assertEqual(pricing.calculate_final_price(1.01, False), Decimal("0.76"))

    def test_stock_label(self):
        self.assertEqual(pricing.get_stock_label(6), "много")
        self.assertEqual(pricing.get_stock_label(5), "мало")
        self.assertEqual(pricing.get_stock_label(0), "мало")

    def test_low_stock_highlight(self):
        self.assertTrue(pricing.is_low_stock(0))
        self.assertTrue(pricing.is_low_stock(3))
        self.assertFalse(pricing.is_low_stock(4))


if __name__ == "__main__":
    unittest.main()
