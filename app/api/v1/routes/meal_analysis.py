import uuid

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.meal_analysis import MealAnalysisRead
from app.schemas.meal_entry import MealEntryRead
from app.services.meal_analysis_service import MealAnalysisService

router = APIRouter(prefix="/meal-analysis", tags=["Análise de Refeição"])


@router.post("", response_model=MealAnalysisRead)
async def analyze_meal_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Envia uma foto de refeição para análise real por IA de visão (Ollama, local)."""
    return await MealAnalysisService(session).analyze(current_user.id, file)


@router.get("", response_model=list[MealAnalysisRead])
async def list_recent_analyses(
    current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    return await MealAnalysisService(session).list_recent(current_user.id)


@router.post("/{analysis_id}/log-meal", response_model=MealEntryRead)
async def log_analysis_as_meal(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Confirma a análise e regista-a como refeição de hoje (liga-se à Fase 2)."""
    return await MealAnalysisService(session).log_as_meal(current_user.id, analysis_id)
