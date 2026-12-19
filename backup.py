"""Offline SQLite backup; run only on a trusted host with the source database."""
import os
import sqlite3
import sys
from pathlib import Path

if len(sys.argv) != 2:
    raise SystemExit("Usage: python backup.py /private/path/backup.sqlite3")
src = Path(os.getenv("DB_PATH", str(Path(__file__).with_name("business.sqlite3")))).resolve()
dst = Path(sys.argv[1]).resolve()
if not src.is_file() or dst.exists() or src == dst:
    raise SystemExit("Source missing or destination already exists")
fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
os.close(fd)
try:
    with sqlite3.connect(src.as_uri() + "?mode=ro", uri=True) as a, sqlite3.connect(dst) as b:
        a.backup(b)
        if b.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Backup integrity check failed")
    print("Backup integrity check: OK")
except Exception:
    dst.unlink(missing_ok=True)
    raise
