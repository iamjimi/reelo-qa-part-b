"""Reconcile Reelo merchant 101, September 2026 in Los Angeles. Python 3.9+."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_data(db):
    db.executescript("""
        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY, merchant_id INTEGER NOT NULL,
            amount NUMERIC NOT NULL, currency TEXT CHECK(currency IN ('USD','HKD')),
            status TEXT NOT NULL, is_test INTEGER CHECK(is_test IN (0,1)),
            created_at TEXT NOT NULL
        );
        CREATE TABLE attributions (order_id INTEGER, post_id TEXT);
    """)
    for table, width in [('orders', 7), ('attributions', 2)]:
        with (ROOT / (table + '.csv')).open(encoding='utf-8-sig', newline='') as f:
            rows = csv.reader(f)
            next(rows)
            marks = ','.join(['?'] * width)
            db.executemany(f'INSERT INTO {table} VALUES ({marks})', rows)


def money(value):
    return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def reconcile(db, reported=None):
    def query(name):
        sql = (ROOT / name).read_text(encoding='utf-8')
        return money(db.execute(sql).fetchone()[0] or 0)

    original, corrected = query('original.sql'), query('corrected.sql')
    counts = Counter(r[0] for r in db.execute('SELECT order_id FROM attributions'))
    expected = sales = replay = Decimal(0)
    print('Order   Original     Expected    Delta (USD)')
    for oid, merchant, amount, currency, status, test, utc in db.execute(
            'SELECT * FROM orders ORDER BY order_id'):
        if merchant != 101:
            continue
        amount = Decimal(str(amount))
        # Reproduce the original JOIN, including duplicate rows.
        old = amount * counts[oid] if '2026-09-01' <= utc < '2026-10-01' else 0
        replay += old
        # Both local month boundaries are UTC-07:00 for this particular month.
        valid = ('2026-09-01 07:00' <= utc < '2026-10-01 07:00'
                 and status == 'paid' and test == 0)
        usd = amount if currency == 'USD' else amount / Decimal('7.8')
        if valid:
            sales += usd
        new = usd if valid and counts[oid] else Decimal(0)
        expected += new
        if old != new:
            print(f'{oid:<7} {old:8.2f} {new:12.2f} {old-new:+12.2f}')
    expected = money(expected)
    print(f'Original SQL: {original} | Corrected SQL: {corrected}')
    print(f'Order check: {expected} | All eligible sales: {money(sales)}')
    if original != money(replay) or corrected != expected:
        raise ValueError('SQL result disagrees with independent order calculation')
    actual = original if reported is None else money(reported)
    print(f'Reported: {actual} | Expected: {expected} | Delta: {actual-expected:+.2f}')
    if actual != original:
        print(f'Reported minus original SQL: {actual-original:+.2f}')
    print('MATCH' if actual == expected else 'MISMATCH')
    return int(actual != expected)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reported', help='actual dashboard USD, default: original SQL')
    args = parser.parse_args()
    db = sqlite3.connect(':memory:')
    try:
        load_data(db)
        result = reconcile(db, args.reported)
    except (ValueError, sqlite3.Error, OSError, ArithmeticError, StopIteration) as exc:
        parser.error(f'Check input or SQL: {exc}')
    finally:
        db.close()
    raise SystemExit(result)
