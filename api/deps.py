"""FastAPI dependencies: DB session and current user."""
from __future__ import annotations

from collections.abc import Generator
from typing import Annotated, Any, Dict, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from pymysql.connections import Connection

from api import db as db_mod
from api import security, users_repo

bearer = HTTPBearer(auto_error=False)


def get_db_dep() -> Generator[Connection, None, None]:
    conn = db_mod.connect()
    try:
        yield conn
    finally:
        conn.close()


def get_current_user_id(
    creds: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer)],
) -> int:
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = security.decode_token(creds.credentials)
        sub = payload.get("sub")
        if sub is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        user_id = int(sub)
    except (JWTError, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return user_id


def get_current_user(
    user_id: Annotated[int, Depends(get_current_user_id)],
    conn: Annotated[Connection, Depends(get_db_dep)],
) -> Dict[str, Any]:
    row = users_repo.get_user_by_id(conn, user_id)
    if row is None:
        raise HTTPException(status_code=401, detail="User not found")
    return row


def require_admin(user: Annotated[Dict[str, Any], Depends(get_current_user)]) -> Dict[str, Any]:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    return user
