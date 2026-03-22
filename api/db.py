"""MySQL connection and schema bootstrap (MAMP, XAMPP, or any MySQL 5.7+ / 8+)."""
from __future__ import annotations

import os
import re
from collections.abc import Generator
from typing import Any

import pymysql
from pymysql.cursors import DictCursor
from pymysql.connections import Connection

def _validate_ident(name: str, max_len: int = 64) -> str:
    if not name or len(name) > max_len or not re.match(r"^[a-zA-Z0-9_]+$", name):
        raise ValueError(
            "Invalid LUNG_CT_DB_NAME: use letters, digits, underscore only "
            f"(got {name!r})."
        )
    return name


def database_name() -> str:
    return _validate_ident(os.environ.get("LUNG_CT_DB_NAME", "lung_ct"))


def _connect_kwargs(*, with_database: bool) -> dict[str, Any]:
    sock = os.environ.get("LUNG_CT_DB_UNIX_SOCKET", "").strip()
    kw: dict[str, Any] = {
        "user": os.environ.get("LUNG_CT_DB_USER", "root"),
        "password": os.environ.get("LUNG_CT_DB_PASSWORD", ""),
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "autocommit": False,
    }
    if sock:
        kw["unix_socket"] = sock
    else:
        kw["host"] = os.environ.get("LUNG_CT_DB_HOST", "127.0.0.1")
        kw["port"] = int(os.environ.get("LUNG_CT_DB_PORT", "3306"))
    if with_database:
        kw["database"] = database_name()
    return kw


def connect() -> Connection:
    """Open a connection to the configured database (callers close when done)."""
    return pymysql.connect(**_connect_kwargs(with_database=True))


def init_db() -> None:
    """Create database and tables if they do not exist."""
    dbn = database_name()
    server = pymysql.connect(**_connect_kwargs(with_database=False))
    try:
        with server.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{dbn}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        server.commit()
    finally:
        server.close()

    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    email VARCHAR(255) NOT NULL,
                    hashed_password VARCHAR(255) NOT NULL,
                    full_name VARCHAR(200) NOT NULL DEFAULT '',
                    role VARCHAR(32) NOT NULL DEFAULT 'clinician',
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY uq_users_email (email)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS predictions (
                    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
                    user_id INT UNSIGNED NOT NULL,
                    filename VARCHAR(512) NOT NULL,
                    label VARCHAR(64) NOT NULL,
                    probability_cancer DOUBLE NOT NULL,
                    patient_name VARCHAR(200) NOT NULL DEFAULT '',
                    patient_mrn VARCHAR(120) NOT NULL DEFAULT '',
                    patient_dob VARCHAR(32) NOT NULL DEFAULT '',
                    cancer_subtype VARCHAR(128) NULL,
                    subtype_causes TEXT NULL,
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    KEY idx_predictions_user (user_id),
                    CONSTRAINT fk_predictions_user
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
        conn.commit()
    finally:
        conn.close()


def get_db() -> Generator[Connection, None, None]:
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
