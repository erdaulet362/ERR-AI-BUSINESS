"""One-time operator migration from an offline SQLite snapshot into an EMPTY PostgreSQL schema.
Never run while either the source or target app is accepting writes. No credentials in arguments.
"""
import argparse
import os
import sqlite3
from pathlib import Path

TABLES = {
    'accounts': ('id', 'email', 'password', 'company'),
    'customers': ('id', 'owner', 'name', 'contact'),
    'products': ('id', 'owner', 'name', 'price', 'stock'),
    'orders': ('id', 'owner', 'customer', 'product', 'qty', 'total', 'status', 'created'),
    'tasks': ('id', 'owner', 'question', 'status', 'result', 'created', 'kind'),
    'report_schedule': ('owner', 'enabled', 'next_run'),
    'webhook_receipts': ('digest', 'created'),
    'events': ('id', 'owner', 'message', 'created'),
}
ALL_TABLES = tuple(TABLES) + ('sessions', 'auth_limits')


def source_rows(source):
    path = Path(source).resolve(strict=True)
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute('BEGIN')
        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise ValueError('SQLite integrity check failed')
        if db.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise ValueError('SQLite foreign keys failed')
        data = {}
        for table, columns in TABLES.items():
            rows = [list(row) for row in db.execute('SELECT ' + ','.join(columns) + ' FROM ' + table)]
            if table == 'tasks':
                for row in rows:
                    if row[3] in ('queued', 'running'):
                        row[3], row[4] = 'failed', 'Migration: resubmit after review.'
            if table == 'report_schedule':
                for row in rows:
                    row[1], row[2] = 0, 0
            data[table] = rows
        return data


def migrate(source, dsn):
    import psycopg
    from psycopg import sql
    data = source_rows(source)
    with psycopg.connect(dsn, sslmode='verify-full', sslrootcert=os.getenv('ERR_DB_ROOTCERT', 'system'), connect_timeout=8) as db:
        db.execute('SET LOCAL search_path TO err_business, pg_catalog')
        db.execute("SET LOCAL lock_timeout = '5000ms'")
        if db.execute('SELECT current_schema()').fetchone()[0] != 'err_business':
            raise RuntimeError('Unexpected target schema')
        # Lock every target table before checking emptiness; prevent concurrent writes.
        qualified = [sql.Identifier('err_business', table) for table in ALL_TABLES]
        db.execute(sql.SQL('LOCK TABLE {} IN ACCESS EXCLUSIVE MODE').format(sql.SQL(', ').join(qualified)))
        for table in ALL_TABLES:
            if db.execute(sql.SQL('SELECT count(*) FROM {}').format(sql.Identifier('err_business', table))).fetchone()[0]:
                raise RuntimeError('Target is not empty; refusing migration')
        for table, columns in TABLES.items():
            statement = sql.SQL('INSERT INTO {} ({}) VALUES ({})').format(sql.Identifier('err_business', table), sql.SQL(',').join(map(sql.Identifier, columns)), sql.SQL(',').join([sql.Placeholder()] * len(columns)))
            if data[table]:
                with db.cursor() as cur:
                    cur.executemany(statement, data[table])
            count = db.execute(sql.SQL('SELECT count(*) FROM {}').format(sql.Identifier('err_business', table))).fetchone()[0]
            if count != len(data[table]):
                raise RuntimeError('Row count mismatch; transaction rolled back')
            if 'id' in columns:
                # ALTER SEQUENCE ... RESTART is transactional, unlike setval().
                seq = db.execute('SELECT pg_get_serial_sequence(%s, %s)', ('err_business.'+table, 'id')).fetchone()[0]
                if not seq or not seq.startswith('err_business.'):
                    raise RuntimeError('Unexpected identity sequence')
                next_id = max((row[0] for row in data[table]), default=0) + 1
                db.execute(sql.SQL('ALTER SEQUENCE {} RESTART WITH {}').format(sql.Identifier(*seq.split('.')), sql.Literal(next_id)))
    return {table: len(rows) for table, rows in data.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', help='Offline checked SQLite backup')
    parser.add_argument('--confirm-empty-target', action='store_true')
    args = parser.parse_args()
    if not args.confirm_empty_target:
        raise SystemExit('Refusing to run without --confirm-empty-target')
    dsn = os.getenv('ERR_MIGRATION_DATABASE_URL')
    if not dsn:
        raise SystemExit('Configure the separate operator connection in the environment')
    try:
        counts = migrate(args.snapshot, dsn)
    except Exception:
        raise SystemExit('Migration failed; no data details printed. Check offline snapshot, credentials, permissions, and empty target.') from None
    print('Migration committed. Row counts:', counts)
    print('Sessions invalidated; pending jobs failed and schedules disabled. Validate restore before opening traffic.')

if __name__ == '__main__':
    main()
