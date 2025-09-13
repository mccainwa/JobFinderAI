from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator
import time
import sqlite3
import logging
from sqlalchemy import exc as sa_exc

from sqlmodel import SQLModel, create_engine, Session


DB_PATH = os.path.join("data", "db.sqlite")
ENGINE = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})


def init_db() -> None:
    global ENGINE
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    # Pre-check: if file exists and is not valid SQLite header, back it up
    try:
        if os.path.exists(DB_PATH) and os.path.getsize(DB_PATH) > 0:
            with open(DB_PATH, "rb") as f:
                sig = f.read(16)
            if not sig.startswith(b"SQLite format 3\x00"):
                ts = time.strftime("%Y%m%d-%H%M%S")
                corrupt = f"{DB_PATH}.corrupt-{ts}"
                os.replace(DB_PATH, corrupt)
                logging.warning("DB file had invalid header. Backed up to %s and recreating.", corrupt)
    except Exception:
        # best-effort
        pass
    from .models import Job, Doc, Profile, ScoreCache, ApplicationReport, BatchApplication  # noqa: F401 - ensure models are imported
    try:
        SQLModel.metadata.create_all(ENGINE)
    except (sa_exc.DatabaseError, sqlite3.DatabaseError) as e:
        msg = str(e).lower()
        if "file is not a database" in msg or "file is encrypted" in msg:
            # Backup the corrupt file and recreate a fresh DB
            try:
                ts = time.strftime("%Y%m%d-%H%M%S")
                corrupt = f"{DB_PATH}.corrupt-{ts}"
                if os.path.exists(DB_PATH):
                    os.replace(DB_PATH, corrupt)
                    logging.warning("Detected corrupt SQLite file. Backed up to %s and recreating.", corrupt)
            except Exception:
                # best-effort
                pass
            # Dispose old engine and recreate
            try:
                ENGINE.dispose()
            except Exception:
                pass
            from sqlmodel import create_engine as _create_engine
            ENGINE = _create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
            # Retry create
            SQLModel.metadata.create_all(ENGINE)
        else:
            raise


@contextmanager
def get_session() -> Iterator[Session]:
    with Session(ENGINE) as session:
        yield session
