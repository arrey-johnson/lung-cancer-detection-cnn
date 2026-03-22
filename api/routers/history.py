"""Authenticated user's prediction history."""
from __future__ import annotations

from typing import Annotated, Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from pymysql.connections import Connection

from api import users_repo
from api.deps import get_current_user, get_db_dep

router = APIRouter(prefix="/me", tags=["me"])


class PredictionRow(BaseModel):
    id: int
    filename: str
    label: str
    probability_cancer: float
    created_at: str
    patient_name: str = ""
    patient_mrn: str = ""
    patient_dob: str = ""
    cancer_subtype: Optional[str] = None
    subtype_causes: Optional[str] = None


@router.get("/predictions", response_model=list[PredictionRow])
def my_predictions(
    user: Annotated[Dict[str, Any], Depends(get_current_user)],
    conn: Annotated[Connection, Depends(get_db_dep)],
):
    rows: List[Dict[str, Any]] = users_repo.list_predictions_for_user(conn, user["id"])
    return [
        PredictionRow(
            id=r["id"],
            filename=r["filename"],
            label=r["label"],
            probability_cancer=float(r["probability_cancer"]),
            created_at=str(r["created_at"]),
            patient_name=str(r.get("patient_name") or ""),
            patient_mrn=str(r.get("patient_mrn") or ""),
            patient_dob=str(r.get("patient_dob") or ""),
            cancer_subtype=r.get("cancer_subtype"),
            subtype_causes=r.get("subtype_causes"),
        )
        for r in rows
    ]
