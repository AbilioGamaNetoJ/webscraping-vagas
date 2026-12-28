"""Filter presets CRUD for reusable pre-scrape configurations."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FilterPreset
from app.schemas import FilterPresetCreate, FilterPresetOut

router = APIRouter(prefix="/api/presets", tags=["presets"])


@router.get("", response_model=list[FilterPresetOut])
def list_presets(db: Session = Depends(get_db)):
    rows = db.execute(
        select(FilterPreset).order_by(FilterPreset.is_default.desc(), FilterPreset.name.asc())
    ).scalars().all()
    return [FilterPresetOut.model_validate(r) for r in rows]


@router.post("", response_model=FilterPresetOut, status_code=201)
def create_preset(payload: FilterPresetCreate, db: Session = Depends(get_db)):
    existing = db.execute(select(FilterPreset).where(FilterPreset.name == payload.name.strip())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Já existe um preset com esse nome.")

    if payload.is_default:
        db.execute(update(FilterPreset).values(is_default=False))

    preset = FilterPreset(
        name=payload.name.strip(),
        is_default=payload.is_default,
        filters_json=payload.filters.model_dump(),
    )
    db.add(preset)
    db.commit()
    db.refresh(preset)
    return FilterPresetOut.model_validate(preset)


@router.delete("/{preset_id}", status_code=204)
def delete_preset(preset_id: uuid.UUID, db: Session = Depends(get_db)):
    preset = db.get(FilterPreset, preset_id)
    if not preset:
        raise HTTPException(status_code=404, detail="Preset não encontrado.")
    db.delete(preset)
    db.commit()
