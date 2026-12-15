"""Consistent SQLite backup/restore to a new file; never overwrite live data."""
import argparse
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile


def copy_database(source, destination):
    source=Path(source).resolve(strict=True)
    destination=Path(destination).absolute()
    if source == destination.resolve() or destination.exists():
        raise FileExistsError("Destination must be a new file")
    fd,temp=tempfile.mkstemp(prefix=".phishguard-backup-",dir=destination.parent)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as original:
            with closing(sqlite3.connect(temp)) as copy:
                original.backup(copy)
                if copy.execute("PRAGMA integrity_check").fetchone()!=("ok",):
                    raise ValueError("Backup integrity check failed")
                tables={r[0] for r in copy.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if not {"review_cases","review_events","local_alerts"} <= tables:
                    raise ValueError("Not a supported case database")
        # Atomic no-overwrite installation into the requested same-directory path.
        os.link(temp,destination)
    finally:
        os.unlink(temp)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=["backup","restore"])
    parser.add_argument("source",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    copy_database(args.source,args.destination)
    print("Verified copy created (source unchanged).")
