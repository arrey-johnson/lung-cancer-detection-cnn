# Lung CT CNN — Runbook

Full-stack app: **TensorFlow/Keras** binary classifier (Cancer vs Normal), **FastAPI** backend with JWT auth and MySQL, **React + Vite** frontend.

---

## 1. Prerequisites

| Requirement | Notes |
|-------------|--------|
| **Python 3.10–3.13** | Same interpreter for training and the API. TensorFlow installs a CPU build on Windows by default. |
| **Node.js** (LTS) + **npm** | For the `frontend/` app. |
| **MySQL 5.7+ or 8+** | Running locally (e.g. XAMPP, WAMP, standalone MySQL). |

Optional: **Git** to clone or update the repo.

---

## 2. Clone / project root

All commands below assume the **repository root** (the folder that contains `api/`, `src/`, `frontend/`, `requirements.txt`).

```powershell
cd path\to\lung-cancer-detection-cnn
```

---

## 3. Python environment

Create and use a virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `pip` times out on large wheels (e.g. TensorFlow), retry with a longer timeout:

```powershell
python -m pip install --default-timeout=600 -r requirements.txt
```

**Note:** On native Windows, TensorFlow 2.11+ typically uses **CPU only**; GPU needs WSL2 or other supported setups.

---

## 4. Environment variables (`.env`)

1. Copy the example file:

   ```powershell
   copy .env.example .env
   ```

2. Edit **`.env`** in the **project root** (same folder as `requirements.txt`). The API loads this file automatically.

**MySQL (required for login, registration, prediction history):**

| Variable | Typical local value |
|----------|---------------------|
| `LUNG_CT_DB_HOST` | `127.0.0.1` |
| `LUNG_CT_DB_PORT` | `3306` |
| `LUNG_CT_DB_USER` | `root` |
| `LUNG_CT_DB_PASSWORD` | Your MySQL password (XAMPP often empty) |
| `LUNG_CT_DB_NAME` | `lung_ct` |

**Optional:**

| Variable | Purpose |
|----------|---------|
| `ADMIN_EMAIL` + `ADMIN_PASSWORD` | If both set, an admin user is created/updated on API startup. |
| `JWT_SECRET` | Secret for signing JWTs (use a long random string in production). |
| `CORS_ORIGINS` | Comma-separated origins; default includes `http://localhost:5173`. |
| `LUNG_CT_MODEL_PATH` | Override path to the `.keras` model file. |
| `LUNG_CT_DATASET_DIR` | Override root folder for `train/` / `test/` / `val` or `valid/`. |
| `LUNG_CT_IMAGES_DIR` | Override image root when using CSV labels. |
| `LUNG_CT_LABELS_CSV` | Path to `labels.csv` when not using split folders. |
| `LUNG_CT_CANCER_THRESHOLD` | Override probability cutoff for “Cancer” (default: `models/cancer_threshold.json` after training). |
| `LUNG_CT_THRESHOLD_JSON` | Custom path to the calibrated threshold JSON. |
| `LUNG_CT_NO_CLASS_WEIGHT` | Set to `1` to disable balanced class weights during training. |
| `LUNG_CT_WEIGHT_DECAY` | AdamW weight decay (default `1e-4`; set `0` for plain Adam). |
| `LUNG_CT_NO_AUGMENTATION` | Set to `1` to disable training-time augmentation. |

Start **MySQL** before the API. On first startup the API creates the database and tables if they do not exist.

---

## 5. Dataset layout (for training)

**Option A — Split folders (used by default when `data/images` has this structure):**

```
data/images/
  train/
    normal/           # negative class
    adenocarcinoma/   # positive (any non-normal folder name → cancer)
    ...
  test/
    ...
  valid/              # or val/
    ...
```

Folder name **`normal`** maps to label **0**; other class folders map to **1** (cancer).

**Option B — CSV manifest:** `data/labels.csv` with columns **`relative_path`** or **`path`**, and **`label`** (`cancer` / `normal` or `0` / `1`), with files under `data/images/` (or `LUNG_CT_IMAGES_DIR`).

### 5.1 Data hygiene (no leakage)

Do **not** put the **same image file** (same filename under the same class) in **train**, **valid**, and **test** — that inflates metrics and hurts real-world performance.

To **merge** `train/` + `valid/` + `test/` and rebuild a stratified **70% / 15% / 15%** split, deduplicating by **(class folder, filename)**:

```powershell
python scripts/repartition_dataset.py --pool --seed 42
```

Use a new `--seed` if you want a different random split. After repartitioning, run **`python -m src.train`** again.

---

## 6. Train the model

You need **`models/best_model.keras`** for predictions. Train from the repo root (venv activated):

```powershell
python -m src.train
```

Training includes:

- **Balanced class weights** (unless `LUNG_CT_NO_CLASS_WEIGHT=1`) for imbalanced normal vs cancer counts.
- **Light augmentation** (horizontal flip, small rotation, small zoom) on the training path only; at inference these layers pass input through unchanged.
- **AdamW** with **weight decay** (`1e-4` by default; override with `LUNG_CT_WEIGHT_DECAY`).
- **ReduceLROnPlateau** and **early stopping** on validation loss.
- After training, **`models/cancer_threshold.json`** is written using the validation set (balanced accuracy). The API uses this threshold unless `LUNG_CT_CANCER_THRESHOLD` is set.

Outputs:

- `models/best_model.keras` — best checkpoint (by validation loss)
- `models/cancer_threshold.json` — calibrated cancer probability threshold
- `models/training_history.json` — metrics per epoch

**Evaluate on the held-out test split:**

```powershell
python -m src.evaluate
```

**Single-image CLI (optional):**

```powershell
python -m src.predict path\to\image.png
```

---

## 7. Run the backend (FastAPI + Uvicorn)

From the **project root**, with venv activated and MySQL running:

```powershell
python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

- API base: **http://127.0.0.1:8000**
- Health: **GET** http://127.0.0.1:8000/health (shows status and configured model path)

If `uvicorn` is not on `PATH`, `python -m uvicorn` (as above) avoids that issue.

---

## 8. Run the frontend

In a **second** terminal:

```powershell
cd frontend
npm install
npm run dev
```

- App URL: **http://localhost:5173**
- Vite proxies **`/api`** → **http://127.0.0.1:8000** (see `frontend/vite.config.ts`).

Register a user or use bootstrapped admin credentials from `.env`, then log in and upload scans.

---

## 9. Typical daily workflow

1. Start **MySQL**.
2. Start **API:** `python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000`  
   After retraining, restart the API (or rely on `--reload`) so it loads the new **`best_model.keras`** and **`cancer_threshold.json`**.
3. Start **frontend:** `cd frontend` → `npm run dev`
4. Open **http://localhost:5173**

---

## 10. Troubleshooting

| Issue | What to try |
|-------|-------------|
| **503 / “Model not found”** on predict | Run training (`python -m src.train`) or set `LUNG_CT_MODEL_PATH` to a valid `.keras` file. |
| **Database connection errors** | Confirm MySQL is running and `.env` host, port, user, password, and database name match your server. |
| **`ModuleNotFoundError` (uvicorn, fastapi, …)** | Activate the correct venv; `pip install -r requirements.txt`. |
| **PowerShell:** `&&` not recognized | Use `;` between commands, or run commands on separate lines. |
| **Protobuf / Streamlit conflict** | TensorFlow may upgrade `protobuf`; if Streamlit breaks in the same env, use a dedicated venv for this project. |
| **Biased predictions (always Cancer)** | Training data may be imbalanced (few “normal” images). Add more normal cases or use class weighting / resampling and retrain. |

---

## 11. Project map

| Path | Role |
|------|------|
| `api/main.py` | FastAPI app entry, `/predict`, `/health` |
| `api/db.py` | MySQL connection and schema bootstrap |
| `src/train.py` | Training script |
| `src/evaluate.py` | Test-set metrics |
| `src/predict.py` | Load model and score one image |
| `src/config.py` | Paths, image size, hyperparameters |
| `frontend/` | React UI |
| `scripts/schema_mysql.sql` | Optional manual SQL (API also creates tables) |
| `scripts/repartition_dataset.py` | Pool splits, dedupe by class+filename, stratified 70/15/15 |

---

## 12. Disclaimer

This project is for **research, education, or demonstration**. It is **not** a substitute for professional medical diagnosis or regulatory-cleared software.
