import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import server
from migrate_sqlite import source_rows

class MigrationSourceTests(unittest.TestCase):
    def test_source_rows_safety(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'ERR_DATABASE_URL': ''}):
            path = str(Path(d) / 'source.sqlite3')
            with patch.object(server, 'DB', path):
                server.init()
                with server.db() as c:
                    c.execute("INSERT INTO accounts VALUES(1,'sample@example.invalid','synthetic-hash','Sample')")
                    c.execute("INSERT INTO sessions VALUES('synthetic-token',1,9999999999)")
                    c.execute("INSERT INTO report_schedule VALUES(1,1,1)")
                    c.execute("INSERT INTO tasks(owner,question,status,result,created,kind) VALUES(1,'Test','queued','',1,'report')")
                result = source_rows(path)
                self.assertEqual(len(result['accounts']), 1)
                self.assertNotIn('sessions', result)
                self.assertEqual(result['tasks'][0][3], 'failed')
                self.assertEqual(result['report_schedule'][0], [1,0,0])
                with server.db() as c:
                    self.assertEqual(c.execute('SELECT status FROM tasks').fetchone()[0], 'queued')
                    self.assertEqual(c.execute('SELECT enabled FROM report_schedule').fetchone()[0], 1)
    def test_missing_source_not_created(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'missing.sqlite3'
            with self.assertRaises(FileNotFoundError): source_rows(path)
            self.assertFalse(path.exists())

if __name__ == '__main__': unittest.main()
