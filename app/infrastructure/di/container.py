from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases.redirect_url_use_case import RedirectUrlUseCase
from app.application.use_cases.shorten_url_use_case import ShortenUrlUseCase
from app.application.use_cases.v2.async_shorten_url_use_case import AsyncShortenUrlUseCase
from app.application.handlers.shorten_url_command_handler import ShortenUrlCommandHandler
from app.config import settings
from app.domain.services.url_shortener_service import UrlShortenerService
from app.infrastructure.database import db_manager
from app.infrastructure.repositories.sql_url_repository import SqlUrlRepository
from app.infrastructure.repositories.sql_task_repository import SqlTaskRepository
from app.infrastructure.queue.redis_queue import RedisQueue, redis_manager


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


# V2 Async Dependencies

async def get_redis_queue() -> RedisQueue:
    """Get Redis queue instance"""
    # Initialize redis manager if not already done
    global redis_manager
    if redis_manager is None:
        from app.infrastructure.queue.redis_queue import RedisConnectionManager
        redis_manager = RedisConnectionManager(settings.redis_url)
    
    redis_client = await redis_manager.get_redis_client()
    return RedisQueue(redis_client)


def get_task_repository(
    session: AsyncSession = Depends(get_db_session),
) -> SqlTaskRepository:
    """Get task repository instance"""
    return SqlTaskRepository(session)


def get_shorten_url_command_handler(
    shorten_url_use_case: ShortenUrlUseCase = Depends(get_shorten_url_use_case),
) -> ShortenUrlCommandHandler:
    """Get command handler for URL shortening"""
    return ShortenUrlCommandHandler(shorten_url_use_case)


async def get_async_shorten_url_use_case(
    task_repository: SqlTaskRepository = Depends(get_task_repository),
    redis_queue: RedisQueue = Depends(get_redis_queue),
) -> AsyncShortenUrlUseCase:
    """Get async URL shortening use case"""
    return AsyncShortenUrlUseCase(task_repository, redis_queue)
