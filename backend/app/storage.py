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
            self.execute(conn,SCHEMA)
            self.execute(conn,"CREATE INDEX IF NOT EXISTS review_cases_created ON review_cases(created_at,id)")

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


def configured_store():
    store=Store(dsn=os.environ.get("PHISHGUARD_DATABASE_URL"),path=os.environ.get("PHISHGUARD_SQLITE_PATH"))
    store.initialize()
    return store
