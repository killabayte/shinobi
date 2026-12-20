import unittest

from boxoffice.report import evening


class Report(unittest.TestCase):
    def test_evening(self):
        lines = evening([1250, 1250], [(1250, 3)], [{"id": 1, "open": True}])
        self.assertEqual(lines, ["Sales 25.00", "Refunds 6.25", "Open disputes 1"])
