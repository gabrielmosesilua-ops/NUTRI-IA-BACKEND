import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories.meal_analysis_repository import MealAnalysisRepository
from app.repositories.meal_entry_repository import MealEntryRepository
from app.schemas.meal_analysis import MealAnalysisRead
from app.schemas.meal_entry import MealEntryRead
from app.services.vision_service import OllamaVisionService, VisionAnalysisError

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic"}


class MealAnalysisService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = MealAnalysisRepository(session)
        self.meals = MealEntryRepository(session)

    async def analyze(self, user_id: uuid.UUID, file: UploadFile) -> MealAnalysisRead:
        if file.content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Formato de imagem não suportado. Envia JPEG, PNG, WEBP ou HEIC.",
            )

        image_bytes = await file.read()
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(image_bytes) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Imagem excede o limite de {settings.MAX_UPLOAD_SIZE_MB}MB.",
            )

        try:
            vision = OllamaVisionService()
            result = await vision.analyze_meal_photo(image_bytes, file.content_type)
        except VisionAnalysisError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Não foi possível analisar a foto agora. {exc}",
            ) from exc

        image_path = self._store_image(user_id, image_bytes, file.filename or "meal.jpg")

        analysis = await self.repo.create(
            user_id=user_id,
            image_path=image_path,
            identified_foods=result.identified_foods,
            calories=result.calories,
            protein_g=result.protein_g,
            carbs_g=result.carbs_g,
            fat_g=result.fat_g,
            fiber_g=result.fiber_g,
            nutritional_score=result.nutritional_score[:1].upper() or "C",
            advantages=result.advantages,
            disadvantages=result.disadvantages,
            ingredients=result.ingredients,
            healthy_alternatives=result.healthy_alternatives,
            notes=result.notes,
        )
        await self.session.commit()
        await self.session.refresh(analysis)
        return MealAnalysisRead.model_validate(analysis, from_attributes=True)

    def _store_image(self, user_id: uuid.UUID, image_bytes: bytes, original_filename: str) -> str:
        upload_dir = Path(settings.UPLOAD_DIR) / "meal-analyses" / str(user_id)
        upload_dir.mkdir(parents=True, exist_ok=True)
        ext = Path(original_filename).suffix or ".jpg"
        filename = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}{ext}"
        path = upload_dir / filename
        path.write_bytes(image_bytes)
        return str(path)

    async def list_recent(self, user_id: uuid.UUID) -> list[MealAnalysisRead]:
        analyses = await self.repo.list_recent(user_id=user_id)
        return [MealAnalysisRead.model_validate(a, from_attributes=True) for a in analyses]

    async def log_as_meal(self, user_id: uuid.UUID, analysis_id: uuid.UUID) -> MealEntryRead:
        analysis = await self.repo.get_by_id(analysis_id, user_id)
        if not analysis:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Análise não encontrada.")
        if analysis.logged_meal_entry_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Esta análise já foi registada como refeição."
            )

        name = ", ".join(analysis.identified_foods) if analysis.identified_foods else "Refeição analisada"
        entry = await self.meals.create(
            user_id=user_id,
            name=name[:255],
            meal_type="outro",
            calories=analysis.calories,
            protein_g=analysis.protein_g,
            carbs_g=analysis.carbs_g,
            fat_g=analysis.fat_g,
            consumed_at=datetime.now(timezone.utc),
        )
        analysis.logged_meal_entry_id = entry.id
        await self.session.commit()
        await self.session.refresh(entry)
        return MealEntryRead.model_validate(entry, from_attributes=True)
