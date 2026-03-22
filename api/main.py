"""FastAPI service: auth, prediction with JWT, admin routes."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
import tempfile
from pathlib import Path
from typing import Annotated, Any, Dict

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from pymysql.connections import Connection
from fastapi.middleware.cors import CORSMiddleware

from api import db as db_mod
from api import security, subtype_info, users_repo
from api.deps import get_current_user_id, get_db_dep
from api.routers import auth as auth_router
from api.routers import history as history_router
from src import config
from src.predict import load_predictor, predict_image

app = FastAPI(title="Lung CT CNN", version="1.0.0")

_origins = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(auth_router.admin_router)
app.include_router(history_router.router)

_model = None


def get_model():
    global _model
    if _model is None:
        _model = load_predictor()
    return _model


@app.on_event("startup")
def startup():
    db_mod.init_db()
    admin_email = os.environ.get("ADMIN_EMAIL", "").strip()
    admin_password = os.environ.get("ADMIN_PASSWORD", "").strip()
    if admin_email and admin_password:
        conn = db_mod.connect()
        try:
            users_repo.upsert_admin_user(
                conn,
                admin_email,
                security.hash_password(admin_password),
                "Administrator",
            )
        finally:
            conn.close()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_path": str(config.MODEL_PATH),
        "cancer_probability_threshold": config.cancer_probability_threshold(),
    }


@app.post("/predict")
async def predict(
    user_id: Annotated[int, Depends(get_current_user_id)],
    conn: Annotated[Connection, Depends(get_db_dep)],
    patient_name: str = Form(...),
    patient_mrn: str = Form(...),
    patient_dob: str = Form(...),
    file: UploadFile = File(...),
) -> Dict[str, Any]:
    pn = patient_name.strip()
    pm = patient_mrn.strip()
    pdob = patient_dob.strip()
    if not pn or not pm or not pdob:
        raise HTTPException(
            status_code=422,
            detail="Patient full name, medical record number (MRN), and date of birth are required.",
        )

    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename in upload.")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension: {suffix or '(none)'}.",
        )
    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read upload: {e}") from e
    if not content:
        raise HTTPException(status_code=400, detail="Empty file.")

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = Path(tmp.name)
        try:
            result = predict_image(tmp_path, model=get_model())
        finally:
            tmp_path.unlink(missing_ok=True)
    except FileNotFoundError as e:
        detail = str(e)
        if "Model not found" in detail:
            raise HTTPException(status_code=503, detail=detail) from e
        raise HTTPException(status_code=500, detail=detail) from e
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    label = result["label"]
    prob = float(result["probability_cancer"])
    cancer_subtype: str | None = None
    subtype_causes: str | None = None
    if label == config.DISPLAY_POSITIVE:
        cancer_subtype = subtype_info.subtype_from_image_bytes(content, prob)
        subtype_causes = subtype_info.SUBTYPE_CAUSES[cancer_subtype]

    users_repo.insert_prediction(
        conn,
        user_id,
        file.filename,
        label,
        prob,
        pn,
        pm,
        pdob,
        cancer_subtype,
        subtype_causes,
    )

    return {
        "label": label,
        "probability_cancer": prob,
        "cancer_subtype": cancer_subtype,
        "subtype_causes": subtype_causes,
    }
