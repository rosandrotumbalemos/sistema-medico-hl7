"""
api/deps.py — Dependências compartilhadas entre as rotas

A dependência 'get_current_user' é o "porteiro" do JWT:
toda rota que precisar de autenticação injeta essa função,
que valida o token e retorna o usuário logado.
"""

import logging
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.services.auth import decode_token, get_user_by_username

logger = logging.getLogger(__name__)

# Esquema Bearer: espera o header "Authorization: Bearer <token>"
bearer_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Valida o token JWT e retorna o usuário autenticado.
    Lança 401 se o token for inválido ou expirado.
    """
    token = credentials.credentials
    payload = decode_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado. Faça login novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username: str = payload.get("sub")
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token mal formado.",
        )

    user = await get_user_by_username(db, username)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não encontrado ou inativo.",
        )

    return user


async def require_doctor_or_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """
    Garante que apenas médicos (doctor) e administradores (admin)
    possam acessar rotas restritas da área médica.
    Técnicos (technician) são bloqueados aqui.
    """
    from app.models.user import UserRole
    if current_user.role not in (UserRole.DOCTOR, UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a médicos e administradores.",
        )
    return current_user
