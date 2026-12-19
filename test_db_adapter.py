import os
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from unittest.mock import patch, MagicMock
from pathlib import Path
from db_adapter import connect, translate, row_factory, Postgres


class AdapterTests(unittest.TestCase):
    def test_sql_translation(self):
        self.assertEqual(translate('BEGIN IMMEDIATE'), 'SELECT pg_advisory_xact_lock(84192357)')
        self.assertEqual(translate('SELECT * FROM products WHERE owner=?'), 'SELECT * FROM products WHERE owner=%s')
        self.assertEqual(translate('INSERT OR IGNORE INTO webhook_receipts VALUES(?,?)'), 'INSERT INTO webhook_receipts VALUES(%s,%s) ON CONFLICT(digest) DO NOTHING')
        self.assertIn('auth_limits.count+1', translate('SET count=count+1'))

    def test_row_compatibility_and_json(self):
        import json
        cursor = MagicMock()
        cursor.description = [MagicMock(), MagicMock()]
        cursor.description[0].name = 'id'
        cursor.description[1].name = 'total'
        row = row_factory(cursor)((1, Decimal('1000000000000')))
        self.assertEqual(row[0], row['id'])
        self.assertEqual(json.loads(json.dumps(dict(row)))['total'], 1000000000000)

    def test_bound_params_and_redacted_integrity_error(self):
        class FakeIntegrityError(Exception):
            pass
        conn = MagicMock()
        adapter = Postgres(conn, FakeIntegrityError)
        adapter.execute('SELECT * FROM customers WHERE name=?', ("' OR 1=1 --",))
        conn.execute.assert_called_once_with('SELECT * FROM customers WHERE name=%s', ("' OR 1=1 --",))
        conn.execute.side_effect = FakeIntegrityError('private customer')
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'Database constraint') as caught:
            adapter.execute('SELECT 1')
        self.assertNotIn('private customer', str(caught.exception))

    def test_sqlite_transaction_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / 'test.sqlite3')
            with connect(path, '') as c:
                c.execute('CREATE TABLE test(id INTEGER PRIMARY KEY)')
                c.execute('INSERT INTO test VALUES(1)')
            with self.assertRaises(ValueError):
                with connect(path, '') as c:
                    c.execute('INSERT INTO test VALUES(2)')
                    raise ValueError('rollback')
            with connect(path, '') as c:
                self.assertEqual(c.execute('SELECT COUNT(*) FROM test').fetchone()[0], 1)

    def test_no_fallback(self):
        import sys
        with tempfile.TemporaryDirectory() as d, patch.dict(sys.modules, {'psycopg': None}):
            path = str(Path(d) / 'must_not_exist.sqlite3')
            with self.assertRaises(ModuleNotFoundError):
                with connect(path, 'postgresql://not-used'): pass
            self.assertFalse(Path(path).exists())

if __name__ == '__main__':
    unittest.main()
