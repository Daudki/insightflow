"""Cognitive Mirror integration routes for Insightflow."""
from pathlib import Path
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user_optional
from app.config.database.connection import get_db
from app.config.settings import settings
from app.seo.meta_tags import generate_meta_tags

# Ensure the local cognitive_mirror package can be imported from the copied folder.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cognitive-mirror"))

try:
    from cognitive_mirror.models.manager import ModelManager
    from cognitive_mirror.services.cache import CacheService
    from cognitive_mirror.services.predictor import PredictorService
except Exception as exc:
    ModelManager = None  # type: ignore
    PredictorService = None  # type: ignore
    CacheService = None  # type: ignore
    _import_error = exc
else:
    _import_error = None

router = APIRouter()


def _ensure_model_manager() -> None:
    if ModelManager is None:
        return
    if not ModelManager.is_healthy():
        try:
            ModelManager.initialize()
        except Exception:
            pass


@router.get("/mindlens", response_class=HTMLResponse)
async def cognitive_mirror_page(request: Request, db: Session = Depends(get_db)):
    _ensure_model_manager()
    meta = generate_meta_tags(
        title="MindLens",
        description="Enter a brief thought and get an emotion, sentiment, and clear mind-state summary inside Insightflow.",
        keywords="mindlens, mind state, emotion analysis, sentiment analysis, ai tool",
        url=f"{settings.APP_URL}/mindlens",
    )
    # Override OpenGraph / Twitter images to MindLens branding
    meta["og:image"] = f"{settings.APP_URL}/static/images/mindlens-og.svg"
    meta["twitter:image"] = f"{settings.APP_URL}/static/images/mindlens-og.svg"
    current_user = get_current_user_optional(request, db)
    return request.app.state.templates.TemplateResponse(
        "cognitive_mirror.html",
        {
            "request": request,
            "title": f"MindLens | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
        },
    )


@router.post("/api/mindlens/predict")
async def cognitive_mirror_predict(request: Request):
    if ModelManager is None or PredictorService is None or CacheService is None:
        raise HTTPException(
            status_code=503,
            detail="Cognitive Mirror is not available because the local package could not be imported.",
        )

    payload = await request.json()
    text = (payload.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="No text provided")

    _ensure_model_manager()
    if not ModelManager or not ModelManager.is_healthy():
        raise HTTPException(
            status_code=503,
            detail="Models are not loaded. Please check server logs or run the model training pipeline.",
        )

    try:
        service = PredictorService(cache_service=CacheService())
        result = service.predict(text)
        return JSONResponse(
            {
                "emotion": result.emotion.get("emotion"),
                "sentiment": result.sentiment.get("sentiment"),
                "confidence": result.emotion.get("confidence"),
                "mind_state": result.mind_state,
                "top_emotions": result.emotion.get("top_emotions", []),
            }
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to analyze text: {str(exc)}",
        )
