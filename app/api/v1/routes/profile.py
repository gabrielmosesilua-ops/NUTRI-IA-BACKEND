from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.profile import ProfileCreate, ProfileRead, ProfileUpdate
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profile", tags=["Perfil"])


@router.post("", response_model=ProfileRead, status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: ProfileCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Chamado uma vez, ao concluir o onboarding."""
    return await ProfileService(session).create_from_onboarding(current_user.id, payload)


@router.get("", response_model=ProfileRead)
async def get_my_profile(
    current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    profile = await ProfileService(session).get_for_user(current_user.id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Perfil ainda não criado.")
    return profile


@router.patch("", response_model=ProfileRead)
async def update_my_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await ProfileService(session).update(current_user.id, payload)
