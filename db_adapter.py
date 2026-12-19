"""Private PostgreSQL adapter for the existing fixed SQL statements."""
import os
import sqlite3
from contextlib import contextmanager
from decimal import Decimal
from threading import BoundedSemaphore

_LIMIT = BoundedSemaphore(12)
_LOCK = 84192357


class Row(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        return super().__getitem__(key)


def row_factory(cursor):
    names = [column.name for column in cursor.description] if cursor.description else []
    def make_row(values):
        return Row(zip(names, (int(v) if isinstance(v, Decimal) and v == v.to_integral_value() else v for v in values)))
    return make_row


def translate(query):
    # Only internal, fixed SQL strings are passed here, never model or user SQL.
    if query == 'BEGIN IMMEDIATE':
        return 'SELECT pg_advisory_xact_lock(84192357)'
    if query.startswith('INSERT OR IGNORE INTO webhook_receipts '):
        query = query.replace('INSERT OR IGNORE', 'INSERT', 1) + ' ON CONFLICT(digest) DO NOTHING'
    query = query.replace('count=count+1', 'count=auth_limits.count+1')
    return query.replace('?', '%s')


class Postgres:
    def __init__(self, conn, integrity_error):
        self.conn = conn
        self.integrity_error = integrity_error

    def execute(self, query, params=()):
        try:
            return self.conn.execute(translate(query), params)
        except self.integrity_error:
            # Never return a PostgreSQL error containing the user's data.
            raise sqlite3.IntegrityError('Database constraint rejected the operation') from None

    def commit(self):
        self.conn.commit()


@contextmanager
def connect(sqlite_path, dsn=None):
    dsn = dsn if dsn is not None else os.environ.get('ERR_DATABASE_URL', '')
    if not dsn:
        conn = sqlite3.connect(sqlite_path, timeout=10)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute('PRAGMA foreign_keys=ON')
            with conn:
                yield conn
        finally:
            conn.close()
        return
    import psycopg
    # No fallback to ephemeral SQLite when PostgreSQL is configured but fails.
    with _LIMIT:
        with psycopg.connect(dsn, sslmode='verify-full', sslrootcert=os.getenv('ERR_DB_ROOTCERT', 'system'), connect_timeout=8, prepare_threshold=None, row_factory=row_factory) as conn:
            conn.execute('SET search_path TO err_business, pg_catalog')
            conn.execute("SET statement_timeout = '8000ms'")
            conn.execute("SET lock_timeout = '5000ms'")
            ident = conn.execute('SELECT current_user AS role, current_schema() AS schema').fetchone()
            if ident['role'] != 'err_business_runtime' or ident['schema'] != 'err_business':
                raise RuntimeError('Unexpected database role or schema')
            conn.commit()
            yield Postgres(conn, psycopg.IntegrityError)
