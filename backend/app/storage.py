"""Feature-only case repository, SQLite for local demos or PostgreSQL."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
import sqlite3
from uuid import uuid4

import psycopg

SCHEMA = """
CREATE TABLE IF NOT EXISTS review_cases (
 id TEXT PRIMARY KEY,
 created_at TEXT NOT NULL,
 kind TEXT NOT NULL CHECK (kind IN ('url','message')),
 score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
 priority TEXT NOT NULL CHECK (priority IN ('low','review','high')),
 signals TEXT NOT NULL,
 status TEXT NOT NULL CHECK (status IN ('open','reviewed','dismissed')),
 version INTEGER NOT NULL CHECK (version >= 1)
)
"""
COLUMNS = "id,created_at,kind,score,priority,signals,status,version"


class StorageUnavailable(RuntimeError):
    pass


class CaseConflict(RuntimeError):
    pass


class Store:
    def __init__(self, dsn=None, path=None):
        self.dsn = dsn
        self.path = path
        if bool(dsn)==bool(path):
            raise StorageUnavailable("Configure exactly one case store.")

    @contextmanager
    def connection(self):
        conn = None
        try:
            conn = psycopg.connect(self.dsn,connect_timeout=5) if self.dsn else sqlite3.connect(self.path,timeout=5)
            with conn:
                if not self.dsn:
                    conn.execute("PRAGMA foreign_keys=ON")
                yield conn
        except (sqlite3.Error, psycopg.Error):
            raise StorageUnavailable("Case storage is unavailable.") from None
        finally:
            if conn is not None:
                conn.close()

    def execute(self,conn,sql,params=()):
        return conn.execute(sql.replace("?", "%s") if self.dsn else sql,params)

    def initialize(self):
        with self.connection() as conn:
            if self.dsn:
                # Serialize first-use schema creation in this dedicated research database.
                self.execute(conn,"SELECT pg_advisory_xact_lock(78841201)")
            self.execute(conn,SCHEMA)
            self.execute(conn,"CREATE INDEX IF NOT EXISTS review_cases_created ON review_cases(created_at,id)")
            self.execute(conn,"""CREATE TABLE IF NOT EXISTS review_events (
                case_id TEXT NOT NULL REFERENCES review_cases(id),
                version INTEGER NOT NULL,
                action TEXT NOT NULL CHECK (action IN ('reviewed','dismissed')),
                reason TEXT NOT NULL CHECK (reason IN ('confirmed','false_positive','inconclusive')),
                occurred_at TEXT NOT NULL,
                PRIMARY KEY(case_id,version)
            )""")
            self.execute(conn,"""CREATE TABLE IF NOT EXISTS local_alerts (
                case_id TEXT PRIMARY KEY REFERENCES review_cases(id),
                created_at TEXT NOT NULL,
                acknowledged_at TEXT
            )""")

    @staticmethod
    def decode(row):
        if row is None:
            return None
        result=dict(zip(COLUMNS.split(","),row))
        result["signals"]=json.loads(result["signals"])
        return result

    def create(self, kind, result):
        if kind not in {"url","message"}:
            raise ValueError("Unsupported case kind")
        key=str(uuid4())
        now=datetime.now(timezone.utc).isoformat()
        fields=(key,now,kind,result["score"],result["priority"],
                json.dumps(result["signals"],separators=(",",":")),"open",1)
        with self.connection() as conn:
            self.execute(conn,"INSERT INTO review_cases ("+COLUMNS+") VALUES (?,?,?,?,?,?,?,?)",fields)
            if result["priority"] == "high":
                self.execute(conn,"INSERT INTO local_alerts(case_id,created_at) VALUES (?,?) ON CONFLICT(case_id) DO NOTHING",(key,now))
            return self.decode(self.execute(conn,"SELECT "+COLUMNS+" FROM review_cases WHERE id=?",(key,)).fetchone())

    def get(self,key):
        with self.connection() as conn:
            return self.decode(self.execute(conn,"SELECT "+COLUMNS+" FROM review_cases WHERE id=?",(key,)).fetchone())

    def list(self,limit=50):
        if not 1<=limit<=100:
            raise ValueError("Invalid limit")
        with self.connection() as conn:
            rows=self.execute(conn,"SELECT "+COLUMNS+" FROM review_cases ORDER BY created_at DESC,id DESC LIMIT ?",(limit,)).fetchall()
            return [self.decode(r) for r in rows]


    def decide(self,key,version,action,reason):
        allowed={"reviewed":{"confirmed","inconclusive"},"dismissed":{"false_positive","inconclusive"}}
        if action not in allowed or reason not in allowed[action] or version<1:
            raise ValueError("Invalid decision")
        with self.connection() as conn:
            changed=self.execute(conn,"UPDATE review_cases SET status=?,version=version+1 WHERE id=? AND version=? AND status='open'",
                                 (action,key,version))
            if changed.rowcount!=1:
                if self.execute(conn,"SELECT id FROM review_cases WHERE id=?",(key,)).fetchone() is None:
                    return None
                raise CaseConflict("Case has already changed.")
            self.execute(conn,"INSERT INTO review_events(case_id,version,action,reason,occurred_at) VALUES (?,?,?,?,?)",
                         (key,version+1,action,reason,datetime.now(timezone.utc).isoformat()))
            return self.decode(self.execute(conn,"SELECT "+COLUMNS+" FROM review_cases WHERE id=?",(key,)).fetchone())

    def history(self,key):
        with self.connection() as conn:
            if self.execute(conn,"SELECT id FROM review_cases WHERE id=?",(key,)).fetchone() is None:
                return None
            fields=("version","action","reason","occurred_at")
            rows=self.execute(conn,"SELECT version,action,reason,occurred_at FROM review_events WHERE case_id=? ORDER BY version",(key,)).fetchall()
            return [dict(zip(fields,r)) for r in rows]


    def alerts(self,limit=50):
        if not 1<=limit<=100:
            raise ValueError("Invalid limit")
        with self.connection() as conn:
            fields=("case_id","created_at","acknowledged_at","score")
            rows=self.execute(conn,"SELECT a.case_id,a.created_at,a.acknowledged_at,c.score FROM local_alerts a JOIN review_cases c ON c.id=a.case_id ORDER BY a.created_at DESC,a.case_id DESC LIMIT ?",(limit,)).fetchall()
            return [dict(zip(fields,r)) for r in rows]

    def acknowledge(self,key):
        with self.connection() as conn:
            self.execute(conn,"UPDATE local_alerts SET acknowledged_at=? WHERE case_id=? AND acknowledged_at IS NULL",
                         (datetime.now(timezone.utc).isoformat(),key))
            row=self.execute(conn,"SELECT case_id,created_at,acknowledged_at FROM local_alerts WHERE case_id=?",(key,)).fetchone()
            return dict(zip(("case_id","created_at","acknowledged_at"),row)) if row else None


    def report(self):
        with self.connection() as conn:
            if self.dsn:
                self.execute(conn,"SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            else:
                self.execute(conn,"BEGIN")
            rows=self.execute(conn,"SELECT priority,status,COUNT(*) FROM review_cases GROUP BY priority,status").fetchall()
            totals={priority:{status:0 for status in ("open","reviewed","dismissed")} for priority in ("low","review","high")}
            for priority,status,count in rows:
                totals[priority][status]=count
            alert_rows=self.execute(conn,"SELECT COUNT(*),COUNT(acknowledged_at) FROM local_alerts").fetchone()
            return {"total_cases":sum(sum(v.values()) for v in totals.values()),
                    "by_priority_and_status":totals,
                    "total_alerts":alert_rows[0],"unacknowledged_alerts":alert_rows[0]-alert_rows[1]}


def configured_store():
    store=Store(dsn=os.environ.get("PHISHGUARD_DATABASE_URL"),path=os.environ.get("PHISHGUARD_SQLITE_PATH"))
    store.initialize()
    return store
