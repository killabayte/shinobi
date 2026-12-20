import unittest

from boxoffice.disputes import settle, waiting


class Disputes(unittest.TestCase):
    def test_settle_closes(self):
        self.assertFalse(settle({"id": 1, "open": True})["open"])

    def test_waiting(self):
        self.assertEqual(waiting([{"id": 1, "open": True}, {"id": 2, "open": False}]), [{"id": 1, "open": True}])
