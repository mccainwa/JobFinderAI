from __future__ import annotations

import json
import sqlite3
import time
import datetime as dt
from pathlib import Path


DB = Path("data/state/cse_state.sqlite")
DB.parent.mkdir(parents=True, exist_ok=True)


def _conn():
    con = sqlite3.connect(DB)
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS cse_calls(
            day TEXT PRIMARY KEY,
            calls INTEGER NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS cse_cache(
            key TEXT PRIMARY KEY,
            fetched_at INTEGER NOT NULL,
            payload TEXT NOT NULL
        )
        """
    )
    return con


def cse_calls_today() -> int:
    day = dt.date.today().isoformat()
    with _conn() as con:
        row = con.execute("SELECT calls FROM cse_calls WHERE day=?", (day,)).fetchone()
        return int(row[0]) if row else 0


def incr_cse_calls(n: int = 1) -> None:
    day = dt.date.today().isoformat()
    with _conn() as con:
        row = con.execute("SELECT calls FROM cse_calls WHERE day=?", (day,)).fetchone()
        if row:
            con.execute("UPDATE cse_calls SET calls=calls+? WHERE day=?", (n, day))
        else:
            con.execute("INSERT INTO cse_calls(day,calls) VALUES(?,?)", (day, n))


def cache_get(key: str, max_age_days: int):
    now = int(time.time())
    min_ts = now - max_age_days * 86400
    with _conn() as con:
        row = con.execute("SELECT payload,fetched_at FROM cse_cache WHERE key=?", (key,)).fetchone()
        if not row:
            return None
        payload, ts = row
        if int(ts) < min_ts:
            return None
        try:
            return json.loads(payload)
        except Exception:
            return None


def cache_set(key: str, payload: dict) -> None:
    now = int(time.time())
    with _conn() as con:
        con.execute(
            "REPLACE INTO cse_cache(key,fetched_at,payload) VALUES(?,?,?)",
            (key, now, json.dumps(payload)),
        )

