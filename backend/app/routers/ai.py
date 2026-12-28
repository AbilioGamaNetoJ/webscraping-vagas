"""AI provider diagnostics, settings, connection test, and LaTeX compiler status."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AISettingsPayload, AITestRequest
from app.services.ai_providers.base import AIProviderError
from app.services.ai_providers.router import (
    get_ai_settings,
    list_provider_statuses,
    resolve_provider,
    save_ai_settings,
)
from app.services.latex_service import check_latex_health

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/status")
async def get_system_ai_status(db: Session = Depends(get_db)):
    latex_ok, latex_detail = await check_latex_health()
    return {
        "providers": [p.model_dump() for p in list_provider_statuses()],
        "settings": get_ai_settings(db).model_dump(),
        "latex": {"available": latex_ok, "detail": latex_detail},
    }


@router.put("/settings", response_model=AISettingsPayload)
def update_ai_settings(payload: AISettingsPayload, db: Session = Depends(get_db)):
    return save_ai_settings(db, payload)


@router.post("/test")
async def test_ai_provider(payload: AITestRequest, db: Session = Depends(get_db)):
    try:
        provider, resolved_model, resolved_effort = resolve_provider(db, payload.provider, payload.model)
        result, used_model = await provider.generate_json(
            system_prompt="Responda apenas no JSON solicitado.",
            user_prompt='Retorne {"ok": true, "message": "Conexão validada com sucesso."}',
            json_schema={
                "type": "object",
                "properties": {
                    "ok": {"type": "boolean"},
                    "message": {"type": "string"},
                },
                "required": ["ok", "message"],
                "additionalProperties": False,
            },
            model=resolved_model,
            effort=resolved_effort,
        )
        return {"ok": True, "provider": provider.provider_id, "model": used_model, "result": result}
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
