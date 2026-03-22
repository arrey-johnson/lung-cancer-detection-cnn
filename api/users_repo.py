"""User and prediction persistence (MySQL via PyMySQL)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pymysql.connections import Connection


def get_user_by_email(conn: Connection, email: str) -> Optional[Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, email, hashed_password, full_name, role, created_at
            FROM users WHERE LOWER(email) = %s
            """,
            (email.strip().lower(),),
        )
        return cur.fetchone()


def get_user_by_id(conn: Connection, user_id: int) -> Optional[Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, email, full_name, role, created_at FROM users WHERE id = %s
            """,
            (user_id,),
        )
        return cur.fetchone()


def create_user(
    conn: Connection,
    email: str,
    hashed_password: str,
    full_name: str,
    role: str = "clinician",
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO users (email, hashed_password, full_name, role)
            VALUES (%s, %s, %s, %s)
            """,
            (email.strip().lower(), hashed_password, full_name.strip(), role),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_users(conn: Connection) -> List[Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, email, full_name, role, created_at FROM users ORDER BY id ASC"
        )
        return list(cur.fetchall())


def insert_prediction(
    conn: Connection,
    user_id: int,
    filename: str,
    label: str,
    probability_cancer: float,
    patient_name: str,
    patient_mrn: str,
    patient_dob: str,
    cancer_subtype: str | None,
    subtype_causes: str | None,
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO predictions (
                user_id, filename, label, probability_cancer,
                patient_name, patient_mrn, patient_dob, cancer_subtype, subtype_causes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user_id,
                filename,
                label,
                probability_cancer,
                patient_name,
                patient_mrn,
                patient_dob,
                cancer_subtype,
                subtype_causes,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_predictions_for_user(
    conn: Connection, user_id: int, limit: int = 50
) -> List[Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, filename, label, probability_cancer, created_at,
                   patient_name, patient_mrn, patient_dob, cancer_subtype, subtype_causes
            FROM predictions WHERE user_id = %s
            ORDER BY id DESC LIMIT %s
            """,
            (user_id, limit),
        )
        return list(cur.fetchall())


def list_predictions_admin(conn: Connection, limit: int = 100) -> List[Dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT p.id, p.filename, p.label, p.probability_cancer, p.created_at,
                   p.patient_name, p.patient_mrn, p.patient_dob, p.cancer_subtype, p.subtype_causes,
                   u.email AS clinician_email, u.full_name AS clinician_name
            FROM predictions p
            JOIN users u ON u.id = p.user_id
            ORDER BY p.id DESC
            LIMIT %s
            """,
            (limit,),
        )
        return list(cur.fetchall())


def count_users(conn: Connection) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS c FROM users")
        row = cur.fetchone()
        return int(row["c"]) if row else 0


def count_predictions(conn: Connection) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS c FROM predictions")
        row = cur.fetchone()
        return int(row["c"]) if row else 0


def count_predictions_by_label(conn: Connection, label_substring: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS c FROM predictions WHERE label LIKE %s",
            (f"%{label_substring}%",),
        )
        row = cur.fetchone()
        return int(row["c"]) if row else 0


def count_predictions_exact_label(conn: Connection, label: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS c FROM predictions WHERE label = %s",
            (label,),
        )
        row = cur.fetchone()
        return int(row["c"]) if row else 0


def count_subtype(conn: Connection, subtype: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS c FROM predictions WHERE cancer_subtype = %s",
            (subtype,),
        )
        row = cur.fetchone()
        return int(row["c"]) if row else 0


def update_user_password(conn: Connection, user_id: int, hashed_password: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE users SET hashed_password = %s WHERE id = %s",
            (hashed_password, user_id),
        )
        n = cur.rowcount
    conn.commit()
    return n > 0


def upsert_admin_user(
    conn: Connection, email: str, password_hash: str, full_name: str
) -> None:
    row = get_user_by_email(conn, email)
    if row is None:
        create_user(conn, email, password_hash, full_name, role="admin")
        return
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE users SET hashed_password = %s, full_name = %s, role = 'admin'
            WHERE id = %s
            """,
            (password_hash, full_name, row["id"]),
        )
    conn.commit()
