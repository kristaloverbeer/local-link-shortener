from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.url import Url


class UrlRepositoryInterface(ABC):
    @abstractmethod
    async def create(self, url: Url) -> Url:
        pass

    @abstractmethod
    async def get_by_short_code(self, short_code: str) -> Url | None:
        pass

    @abstractmethod
    async def get_by_id(self, id: UUID) -> Url | None:
        pass

    @abstractmethod
    async def find_all(self, limit: int = 100, offset: int = 0) -> list[Url]:
        pass

    @abstractmethod
    async def increment_click_count(self, url: Url) -> Url:
        pass

    @abstractmethod
    async def delete(self, url: Url) -> UUID:
        pass
