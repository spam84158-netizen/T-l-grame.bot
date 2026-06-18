"""
Gestionnaire de base de données – compatible SQLite et MySQL.
"""
from __future__ import annotations

import sqlite3
import logging
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Generator

from config import (
    DB_TYPE, DB_PATH, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
)

logger = logging.getLogger(__name__)

# ── Helpers de connexion ──────────────────────────────────────────────────────

def _get_sqlite_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _get_mysql_conn():
    try:
        import mysql.connector
    except ImportError:
        raise RuntimeError("mysql-connector-python non installé. Lancez : pip install mysql-connector-python")
    return mysql.connector.connect(
        host=DB_HOST, port=DB_PORT, database=DB_NAME,
        user=DB_USER, password=DB_PASSWORD,
        autocommit=False
    )


@contextmanager
def get_conn() -> Generator[Any, None, None]:
    """Context manager renvoyant une connexion selon DB_TYPE."""
    conn = _get_sqlite_conn() if DB_TYPE == "sqlite" else _get_mysql_conn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ph() -> str:
    """Placeholder de paramètre selon le driver."""
    return "?" if DB_TYPE == "sqlite" else "%s"


# ── Initialisation du schéma ──────────────────────────────────────────────────

CREATE_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id            INTEGER PRIMARY KEY,
        user_id       BIGINT  NOT NULL UNIQUE,
        username      TEXT,
        full_name     TEXT,
        step          INTEGER NOT NULL DEFAULT 0,
        -- 0=nouveau 1=canaux OK 2=promo envoyée 3=dépôt envoyé 4=actif
        is_active     INTEGER NOT NULL DEFAULT 0,
        is_banned     INTEGER NOT NULL DEFAULT 0,
        created_at    TEXT    NOT NULL,
        activated_at  TEXT,
        banned_at     TEXT,
        banned_reason TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS channels (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id    TEXT    NOT NULL UNIQUE,
        title      TEXT    NOT NULL,
        invite_url TEXT    NOT NULL,
        is_active  INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS promo_submissions (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id       BIGINT  NOT NULL,
        file_id       TEXT    NOT NULL,
        status        TEXT    NOT NULL DEFAULT 'pending',
        -- pending | approved | rejected
        admin_note    TEXT,
        submitted_at  TEXT    NOT NULL,
        reviewed_at   TEXT,
        reviewed_by   BIGINT,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS deposit_submissions (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id       BIGINT  NOT NULL,
        file_id       TEXT    NOT NULL,
        amount_label  TEXT,
        status        TEXT    NOT NULL DEFAULT 'pending',
        admin_note    TEXT,
        submitted_at  TEXT    NOT NULL,
        reviewed_at   TEXT,
        reviewed_by   BIGINT,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS predictions (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        category    TEXT NOT NULL,
        -- football | lucky_jet | aviator
        content     TEXT NOT NULL,
        image_file_id TEXT,
        created_at  TEXT NOT NULL,
        created_by  BIGINT NOT NULL,
        is_visible  INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS bot_images (
        key_name  TEXT PRIMARY KEY,
        file_id   TEXT,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS admins (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    BIGINT  NOT NULL UNIQUE,
        added_by   BIGINT,
        added_at   TEXT    NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS broadcast_log (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        message    TEXT NOT NULL,
        sent_by    BIGINT NOT NULL,
        sent_at    TEXT NOT NULL,
        total_sent INTEGER DEFAULT 0
    )
    """,
]


def init_db() -> None:
    """Crée toutes les tables si elles n'existent pas."""
    with get_conn() as conn:
        cur = conn.cursor()
        for stmt in CREATE_STATEMENTS:
            # MySQL : remplacer INTEGER PRIMARY KEY AUTOINCREMENT par AUTO_INCREMENT
            if DB_TYPE == "mysql":
                stmt = stmt.replace(
                    "INTEGER PRIMARY KEY AUTOINCREMENT",
                    "INT AUTO_INCREMENT PRIMARY KEY"
                ).replace("INTEGER PRIMARY KEY", "INT PRIMARY KEY")
            cur.execute(stmt)
    logger.info("Base de données initialisée (%s)", DB_TYPE)


# ── USERS ─────────────────────────────────────────────────────────────────────

def upsert_user(user_id: int, username: str | None, full_name: str) -> None:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"SELECT id FROM users WHERE user_id={p}", (user_id,)
        )
        if not cur.fetchone():
            cur.execute(
                f"""INSERT INTO users (user_id, username, full_name, step, created_at)
                    VALUES ({p},{p},{p},0,{p})""",
                (user_id, username, full_name, _now())
            )
        else:
            cur.execute(
                f"UPDATE users SET username={p}, full_name={p} WHERE user_id={p}",
                (username, full_name, user_id)
            )


def get_user(user_id: int) -> dict | None:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM users WHERE user_id={p}", (user_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def set_user_step(user_id: int, step: int) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"UPDATE users SET step={p} WHERE user_id={p}", (step, user_id)
        )


def activate_user(user_id: int) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"UPDATE users SET is_active=1, step=4, activated_at={p} WHERE user_id={p}",
            (_now(), user_id)
        )


def ban_user(user_id: int, reason: str = "") -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"UPDATE users SET is_banned=1, banned_at={p}, banned_reason={p} WHERE user_id={p}",
            (_now(), reason, user_id)
        )


def unban_user(user_id: int) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"UPDATE users SET is_banned=0 WHERE user_id={p}", (user_id,)
        )


def get_all_active_users() -> list[dict]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE is_active=1 AND is_banned=0")
        return [dict(r) for r in cur.fetchall()]


def get_stats() -> dict:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM users WHERE is_active=1")
        active = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM users WHERE is_banned=1")
        banned = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM users WHERE step=2")
        pending_promo = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM users WHERE step=3")
        pending_deposit = cur.fetchone()[0]
    return {
        "total": total, "active": active, "banned": banned,
        "pending_promo": pending_promo, "pending_deposit": pending_deposit,
    }


# ── CHANNELS ──────────────────────────────────────────────────────────────────

def add_channel(chat_id: str, title: str, invite_url: str) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"""INSERT INTO channels (chat_id, title, invite_url)
                VALUES ({p},{p},{p})
                ON CONFLICT(chat_id) DO UPDATE SET title={p}, invite_url={p}""" if DB_TYPE == "sqlite" else
            f"""INSERT INTO channels (chat_id, title, invite_url)
                VALUES ({p},{p},{p})
                ON DUPLICATE KEY UPDATE title={p}, invite_url={p}""",
            (chat_id, title, invite_url, title, invite_url)
        )


def remove_channel(chat_id: str) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"DELETE FROM channels WHERE chat_id={p}", (chat_id,)
        )


def get_channels() -> list[dict]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM channels WHERE is_active=1")
        return [dict(r) for r in cur.fetchall()]


# ── PROMO SUBMISSIONS ─────────────────────────────────────────────────────────

def add_promo_submission(user_id: int, file_id: str) -> int:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""INSERT INTO promo_submissions (user_id, file_id, submitted_at)
                VALUES ({p},{p},{p})""",
            (user_id, file_id, _now())
        )
        return cur.lastrowid


def review_promo(submission_id: int, status: str, admin_id: int, note: str = "") -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"""UPDATE promo_submissions
                SET status={p}, reviewed_at={p}, reviewed_by={p}, admin_note={p}
                WHERE id={p}""",
            (status, _now(), admin_id, note, submission_id)
        )


def get_pending_promos() -> list[dict]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT ps.*, u.username, u.full_name
               FROM promo_submissions ps
               JOIN users u ON u.user_id = ps.user_id
               WHERE ps.status='pending'
               ORDER BY ps.submitted_at"""
        )
        return [dict(r) for r in cur.fetchall()]


def get_promo_by_id(sub_id: int) -> dict | None:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM promo_submissions WHERE id={p}", (sub_id,))
        row = cur.fetchone()
        return dict(row) if row else None


# ── DEPOSIT SUBMISSIONS ───────────────────────────────────────────────────────

def add_deposit_submission(user_id: int, file_id: str, amount_label: str = "") -> int:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""INSERT INTO deposit_submissions (user_id, file_id, amount_label, submitted_at)
                VALUES ({p},{p},{p},{p})""",
            (user_id, file_id, amount_label, _now())
        )
        return cur.lastrowid


def review_deposit(submission_id: int, status: str, admin_id: int, note: str = "") -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"""UPDATE deposit_submissions
                SET status={p}, reviewed_at={p}, reviewed_by={p}, admin_note={p}
                WHERE id={p}""",
            (status, _now(), admin_id, note, submission_id)
        )


def get_pending_deposits() -> list[dict]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT ds.*, u.username, u.full_name
               FROM deposit_submissions ds
               JOIN users u ON u.user_id = ds.user_id
               WHERE ds.status='pending'
               ORDER BY ds.submitted_at"""
        )
        return [dict(r) for r in cur.fetchall()]


def get_deposit_by_id(sub_id: int) -> dict | None:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM deposit_submissions WHERE id={p}", (sub_id,))
        row = cur.fetchone()
        return dict(row) if row else None


# ── PREDICTIONS ───────────────────────────────────────────────────────────────

def add_prediction(category: str, content: str, image_file_id: str | None,
                   created_by: int) -> int:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""INSERT INTO predictions (category, content, image_file_id, created_at, created_by)
                VALUES ({p},{p},{p},{p},{p})""",
            (category, content, image_file_id, _now(), created_by)
        )
        return cur.lastrowid


def get_predictions(category: str, limit: int = 5) -> list[dict]:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""SELECT * FROM predictions
                WHERE category={p} AND is_visible=1
                ORDER BY created_at DESC LIMIT {p}""",
            (category, limit)
        )
        return [dict(r) for r in cur.fetchall()]


def delete_prediction(pred_id: int) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"UPDATE predictions SET is_visible=0 WHERE id={p}", (pred_id,)
        )


# ── BOT IMAGES ────────────────────────────────────────────────────────────────

def set_bot_image(key_name: str, file_id: str) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"""INSERT INTO bot_images (key_name, file_id, updated_at)
                VALUES ({p},{p},{p})
                ON CONFLICT(key_name) DO UPDATE SET file_id={p}, updated_at={p}""" if DB_TYPE == "sqlite" else
            f"""INSERT INTO bot_images (key_name, file_id, updated_at)
                VALUES ({p},{p},{p})
                ON DUPLICATE KEY UPDATE file_id={p}, updated_at={p}""",
            (key_name, file_id, _now(), file_id, _now())
        )


def get_bot_image(key_name: str) -> str | None:
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT file_id FROM bot_images WHERE key_name={p}", (key_name,))
        row = cur.fetchone()
        return row[0] if row else None


def get_all_images() -> list[dict]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM bot_images ORDER BY key_name")
        return [dict(r) for r in cur.fetchall()]


# ── ADMINS ────────────────────────────────────────────────────────────────────

def add_admin(user_id: int, added_by: int) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"""INSERT OR IGNORE INTO admins (user_id, added_by, added_at)
                VALUES ({p},{p},{p})""" if DB_TYPE == "sqlite" else
            f"""INSERT IGNORE INTO admins (user_id, added_by, added_at)
                VALUES ({p},{p},{p})""",
            (user_id, added_by, _now())
        )


def remove_admin(user_id: int) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"DELETE FROM admins WHERE user_id={p}", (user_id,)
        )


def get_admins() -> list[dict]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM admins")
        return [dict(r) for r in cur.fetchall()]


def is_admin(user_id: int, config_admins: list[int]) -> bool:
    if user_id in config_admins:
        return True
    p = ph()
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT id FROM admins WHERE user_id={p}", (user_id,))
        return bool(cur.fetchone())


# ── BROADCAST LOG ─────────────────────────────────────────────────────────────

def log_broadcast(message: str, sent_by: int, total_sent: int) -> None:
    p = ph()
    with get_conn() as conn:
        conn.cursor().execute(
            f"""INSERT INTO broadcast_log (message, sent_by, sent_at, total_sent)
                VALUES ({p},{p},{p},{p})""",
            (message, sent_by, _now(), total_sent)
        )


# ── Utilitaire ────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
