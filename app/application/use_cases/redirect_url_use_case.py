from app.domain.entities.url import Url
from app.domain.repositories.url_repository import UrlRepositoryInterface


class RedirectUrlUseCase:
    def __init__(self, url_repository: UrlRepositoryInterface):
        self.url_repository = url_repository

    async def execute(self, short_code: str) -> tuple[Url | None, bool]:
        # Get URL from short code from database
        url_entity = await self.url_repository.get_by_short_code(short_code)
        # Ensure URL exists in database
        if not url_entity:
            return None, False
        # Increment click count and get updated entity
        updated_url_entity = await self.url_repository.increment_click_count(url_entity)
        return updated_url_entity, True
