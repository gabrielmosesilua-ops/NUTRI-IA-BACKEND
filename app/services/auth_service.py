import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenPair


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.refresh_tokens = RefreshTokenRepository(session)

    async def register(self, *, email: str, password: str, name: str) -> User:
        existing = await self.users.get_by_email(email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="Este e-mail já está registado."
            )
        user = await self.users.create(
            email=email, hashed_password=hash_password(password), name=name
        )
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def authenticate(self, *, email: str, password: str) -> User:
        user = await self.users.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="E-mail ou password incorretos."
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Esta conta está desativada."
            )
        return user

    async def issue_tokens(self, user: User, device_label: str | None = None) -> TokenPair:
        access_token, _, _ = create_access_token(str(user.id))
        refresh_token, refresh_jti, refresh_expires = create_refresh_token(str(user.id))

        await self.refresh_tokens.create(
            user_id=user.id,
            jti=refresh_jti,
            expires_at=refresh_expires,
            device_label=device_label,
        )
        await self.session.commit()

        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def refresh(self, refresh_token: str) -> TokenPair:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido.")

        jti = payload.get("jti")
        stored = await self.refresh_tokens.get_by_jti(jti) if jti else None
        if not stored or stored.revoked:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sessão expirada. Faça login novamente.")
        if stored.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sessão expirada. Faça login novamente.")

        # Rotate: revoke the old refresh token and issue a brand new pair.
        await self.refresh_tokens.revoke(jti)
        user = await self.users.get_by_id(uuid.UUID(payload["sub"]))
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Utilizador inválido.")

        return await self.issue_tokens(user, device_label=stored.device_label)

    async def logout(self, refresh_token: str) -> None:
        payload = decode_token(refresh_token)
        if payload and payload.get("jti"):
            await self.refresh_tokens.revoke(payload["jti"])
            await self.session.commit()
