"""Run with python -B -m unittest -v test_revenue."""
from contextlib import redirect_stdout
from io import StringIO
import sqlite3
import unittest

from reconcile import ROOT, load_data, reconcile


class RevenueTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        load_data(self.db)

    def revenue(self, name='corrected.sql'):
        sql = (ROOT / name).read_text(encoding='utf-8')
        return self.db.execute(sql).fetchone()[0]

    def test_sample(self):
        self.assertEqual(self.revenue('original.sql'), 3580)
        self.assertEqual(self.revenue(), 1600)
        with redirect_stdout(StringIO()):
            self.assertEqual(reconcile(self.db), 1)
            self.assertEqual(reconcile(self.db, '1600'), 0)

    def test_boundaries(self):
        for utc, expected in [('2026-09-01 06:59:59', 1300),
                              ('2026-09-01 07:00:00', 1600),
                              ('2026-10-01 06:59:59', 1600),
                              ('2026-10-01 07:00:00', 1300)]:
            with self.subTest(utc=utc):
                self.db.execute('UPDATE orders SET created_at=? WHERE order_id=1001', (utc,))
                self.assertEqual(self.revenue(), expected)

    def test_equal_amounts_and_multiple_posts(self):
        self.db.execute("INSERT INTO attributions VALUES (1001,'P09')")
        self.db.execute('UPDATE orders SET amount=300 WHERE order_id=1010')
        self.assertEqual(self.revenue(), 1750)

    def test_merchant_isolation(self):
        self.db.execute('UPDATE orders SET merchant_id=202 WHERE order_id=1002')
        self.assertEqual(self.revenue(), 1150)

    def test_no_eligible_orders(self):
        self.db.execute("UPDATE orders SET status='refunded'")
        self.assertEqual(self.revenue(), 0)
