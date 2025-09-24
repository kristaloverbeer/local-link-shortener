from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases.redirect_url_use_case import RedirectUrlUseCase
from app.application.use_cases.shorten_url_use_case import ShortenUrlUseCase
from app.domain.services.url_shortener_service import UrlShortenerService
from app.infrastructure.database import db_manager
from app.infrastructure.repositories.sql_url_repository import SqlUrlRepository


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency to get database session.

    Usage in FastAPI routes:
        @app.get("/items/")
        async def read_items(session: AsyncSession = Depends(get_db_session)):
            # Your database operations here
            pass
    """
    async with db_manager.get_session() as session:
        yield session


def get_url_shortener_service() -> UrlShortenerService:
    return UrlShortenerService()


def get_url_repository(
    session: AsyncSession = Depends(get_db_session),
) -> SqlUrlRepository:
    return SqlUrlRepository(session)


def get_shorten_url_use_case(
    url_repository: SqlUrlRepository = Depends(get_url_repository),
    url_shortener_service: UrlShortenerService = Depends(get_url_shortener_service),
) -> ShortenUrlUseCase:
    return ShortenUrlUseCase(url_repository, url_shortener_service)


def get_redirect_url_use_case(
    url_repository: SqlUrlRepository = Depends(get_url_repository),
) -> RedirectUrlUseCase:
    return RedirectUrlUseCase(url_repository)
