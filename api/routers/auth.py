"""Register, login, profile, password reset placeholder, admin listing."""
from __future__ import annotations

import os
import secrets
from typing import Annotated, Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from pymysql.connections import Connection

from api import security, subtype_info, users_repo
from api.deps import get_current_user, get_db_dep, require_admin
from src import config

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=200)


class LoginBody(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    created_at: str


class ForgotPasswordBody(BaseModel):
    email: EmailStr


class ResetPasswordBody(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class ChangePasswordBody(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


# In-memory reset tokens for demo only (lost on restart).
_reset_tokens: dict[str, str] = {}


@router.post("/register", response_model=TokenResponse)
def register(body: RegisterBody, conn: Annotated[Connection, Depends(get_db_dep)]):
    if users_repo.get_user_by_email(conn, body.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = security.hash_password(body.password)
    uid = users_repo.create_user(
        conn, body.email, hashed, body.full_name or body.email.split("@")[0]
    )
    token = security.create_access_token(str(uid), {"role": "clinician"})
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginBody, conn: Annotated[Connection, Depends(get_db_dep)]):
    row = users_repo.get_user_by_email(conn, body.email)
    if row is None or not security.verify_password(body.password, row["hashed_password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    token = security.create_access_token(
        str(row["id"]), {"role": row["role"]}
    )
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
def me(user: Annotated[Dict[str, Any], Depends(get_current_user)]):
    return UserOut(
        id=user["id"],
        email=user["email"],
        full_name=user["full_name"] or "",
        role=user["role"],
        created_at=str(user["created_at"]),
    )


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordBody):
    """Always returns success to avoid email enumeration."""
    token = secrets.token_urlsafe(32)
    _reset_tokens[token] = body.email.lower().strip()
    if os.environ.get("LUNG_CT_DEBUG_RESET", "").lower() in ("1", "true", "yes"):
        return {"ok": True, "debug_reset_token": token}
    return {"ok": True, "message": "If an account exists, password reset instructions would be sent."}


@router.post("/change-password")
def change_password(
    body: ChangePasswordBody,
    user: Annotated[Dict[str, Any], Depends(get_current_user)],
    conn: Annotated[Connection, Depends(get_db_dep)],
):
    row = users_repo.get_user_by_email(conn, user["email"])
    if row is None or not security.verify_password(body.current_password, row["hashed_password"]):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=400, detail="New password must differ from the current one")
    new_hash = security.hash_password(body.new_password)
    if not users_repo.update_user_password(conn, int(user["id"]), new_hash):
        raise HTTPException(status_code=500, detail="Could not update password")
    return {"ok": True}


@router.post("/reset-password")
def reset_password(body: ResetPasswordBody, conn: Annotated[Connection, Depends(get_db_dep)]):
    email = _reset_tokens.pop(body.token, None)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    row = users_repo.get_user_by_email(conn, email)
    if row is None:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    new_hash = security.hash_password(body.new_password)
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE users SET hashed_password = %s WHERE id = %s",
            (new_hash, row["id"]),
        )
    conn.commit()
    return {"ok": True}


admin_router = APIRouter(prefix="/admin", tags=["admin"])


@admin_router.get("/users", response_model=list[UserOut])
def admin_list_users(
    _: Annotated[Dict[str, Any], Depends(require_admin)],
    conn: Annotated[Connection, Depends(get_db_dep)],
):
    rows = users_repo.list_users(conn)
    return [
        UserOut(
            id=r["id"],
            email=r["email"],
            full_name=r["full_name"] or "",
            role=r["role"],
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


class AdminSetPasswordBody(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class AdminScanRow(BaseModel):
    id: int
    filename: str
    label: str
    probability_cancer: float
    created_at: str
    patient_name: str
    patient_mrn: str
    patient_dob: str
    cancer_subtype: Optional[str] = None
    clinician_email: str
    clinician_name: str


@admin_router.get("/stats")
def admin_stats(
    _: Annotated[Dict[str, Any], Depends(require_admin)],
    conn: Annotated[Connection, Depends(get_db_dep)],
):
    total = users_repo.count_predictions(conn)
    pos = users_repo.count_predictions_exact_label(conn, config.DISPLAY_POSITIVE)
    neg = users_repo.count_predictions_exact_label(conn, config.DISPLAY_NEGATIVE)
    return {
        "users": users_repo.count_users(conn),
        "predictions_recorded": total,
        "scans_positive": pos,
        "scans_normal": neg,
        "subtype_adenocarcinoma": users_repo.count_subtype(
            conn, subtype_info.ADENOCARCINOMA
        ),
        "subtype_squamous": users_repo.count_subtype(
            conn, subtype_info.SQUAMOUS_CELL
        ),
    }


@admin_router.post("/users/{user_id}/password")
def admin_set_user_password(
    user_id: int,
    body: AdminSetPasswordBody,
    _: Annotated[Dict[str, Any], Depends(require_admin)],
    conn: Annotated[Connection, Depends(get_db_dep)],
):
    target = users_repo.get_user_by_id(conn, user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found")
    new_hash = security.hash_password(body.new_password)
    if not users_repo.update_user_password(conn, user_id, new_hash):
        raise HTTPException(status_code=500, detail="Could not update password")
    return {"ok": True}


@admin_router.get("/predictions", response_model=list[AdminScanRow])
def admin_recent_scans(
    _: Annotated[Dict[str, Any], Depends(require_admin)],
    conn: Annotated[Connection, Depends(get_db_dep)],
    limit: int = 75,
):
    cap = max(1, min(limit, 200))
    rows = users_repo.list_predictions_admin(conn, cap)
    return [
        AdminScanRow(
            id=r["id"],
            filename=r["filename"],
            label=r["label"],
            probability_cancer=float(r["probability_cancer"]),
            created_at=str(r["created_at"]),
            patient_name=str(r.get("patient_name") or ""),
            patient_mrn=str(r.get("patient_mrn") or ""),
            patient_dob=str(r.get("patient_dob") or ""),
            cancer_subtype=r.get("cancer_subtype"),
            clinician_email=str(r.get("clinician_email") or ""),
            clinician_name=str(r.get("clinician_name") or ""),
        )
        for r in rows
    ]
