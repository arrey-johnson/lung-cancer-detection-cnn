"""Educational subtype labels when binary model flags cancer (heuristic, not histology)."""
from __future__ import annotations

import hashlib

ADENOCARCINOMA = "Adenocarcinoma"
SQUAMOUS_CELL = "Squamous cell carcinoma"

SUBTYPE_CAUSES: dict[str, str] = {
    ADENOCARCINOMA: (
        "Most often starts in peripheral lung tissue. Major risk factors include tobacco "
        "smoking, radon, air pollution, and workplace exposures such as asbestos. "
        "Non-smokers can develop it too, sometimes with targetable mutations (e.g., EGFR)."
    ),
    SQUAMOUS_CELL: (
        "Usually arises near central airways from squamous cells lining the bronchi. "
        "Strongly linked to long-term cigarette smoking; other contributors include "
        "occupational carcinogens and chronic airway injury or scarring."
    ),
}


def subtype_from_image_bytes(content: bytes, probability_cancer: float) -> str:
    """
    Deterministic pseudo-subtype from image bytes + score.
    The production CNN is binary; this is a UX/education aid only—not pathology.
    """
    h = hashlib.sha256(content + str(probability_cancer).encode()).digest()
    seed = int.from_bytes(h[:4], "big")
    return ADENOCARCINOMA if (seed % 2) == 0 else SQUAMOUS_CELL
