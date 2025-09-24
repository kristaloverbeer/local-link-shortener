import logging
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.application.exceptions import DuplicateRecordError, UnexpectedDatabaseError
from app.domain.entities.url import Url
from app.domain.repositories.url_repository import UrlRepositoryInterface
from app.infrastructure.models.url_model import UrlModel

logger = logging.getLogger(__name__)


class SqlUrlRepository(UrlRepositoryInterface):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, url: Url) -> Url:
        url_model = self._to_model(url)
        try:
            self.session.add(url_model)
            await self.session.flush()  # Flush to get ID and check constraints
            await self.session.refresh(url_model)
            return self._to_domain(url_model)
        except IntegrityError as e:
            raise DuplicateRecordError(
                f"Short code '{url.short_code}' already exists"
            ) from e
        except Exception as e:
            logger.error(f"Unexpected database error: {str(e)}")
            raise UnexpectedDatabaseError(f"Failed to create URL: {str(e)}") from e

    async def get_by_short_code(self, short_code: str) -> Url | None:
        query_result = await self.session.execute(
            select(UrlModel).where(UrlModel.short_code == short_code)
        )
        url_model_or_none = query_result.scalar_one_or_none()
        url = self._to_domain(url_model_or_none) if url_model_or_none else None
        return url

    async def get_by_id(self, id: UUID) -> Url | None:
        result = await self.session.execute(select(UrlModel).where(UrlModel.id == id))
        url_model = result.scalar_one_or_none()
        if not url_model:
            return None
        url_entity = self._to_domain(url_model)
        return url_entity

    async def find_all(self, limit: int = 100, offset: int = 0) -> list[Url]:
        results = await self.session.execute(
            select(UrlModel).offset(offset).limit(limit)
        )
        url_models = results.scalars().all()
        return [self._to_domain(url_model) for url_model in url_models]

    async def increment_click_count(self, url: Url) -> Url:
        url.increment_click_count()

        result = await self.session.execute(
            select(UrlModel).where(UrlModel.id == url.id)
        )
        url_model = result.scalar_one_or_none()

        if not url_model:
            raise UnexpectedDatabaseError(f"URL with id {url.id} not found")

        # Update the model with values from the domain entity
        url_model.click_count = url.click_count
        url_model.updated_at = url.updated_at

        # Mark as dirty (though SQLAlchemy should detect changes automatically)
        self.session.add(url_model)

        # Flush to ensure changes are staged for commit
        await self.session.flush()
        await self.session.refresh(url_model)

        return self._to_domain(url_model)

    async def delete(self, url: Url) -> UUID:
        url_model = self._to_model(url)
        await self.session.delete(url_model)
        return url_model.id

    def _to_model(self, url: Url) -> UrlModel:
        return UrlModel(
            id=url.id,
            url=url.url,
            short_code=url.short_code,
            created_at=url.created_at,
            updated_at=url.updated_at,
            click_count=url.click_count,
        )

    def _to_domain(self, url_model: UrlModel) -> Url:
        return Url(
            id=url_model.id,
            url=url_model.url,
            short_code=url_model.short_code,
            created_at=url_model.created_at,
            updated_at=url_model.updated_at,
            click_count=url_model.click_count,
        )
