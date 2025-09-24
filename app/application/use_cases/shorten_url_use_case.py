from app.application.exceptions import (
    DuplicateRecordError,
    InvalidUrlException,
    UnexpectedDatabaseError,
)
from app.config import settings
from app.domain.entities.url import Url
from app.domain.repositories.url_repository import UrlRepositoryInterface
from app.domain.services.url_shortener_service import UrlShortenerService


class ShortenUrlUseCase:
    def __init__(
        self,
        url_repository: UrlRepositoryInterface,
        url_shortener_service: UrlShortenerService,
    ):
        self.url_repository = url_repository
        self.url_shortener_service = url_shortener_service

    async def execute(self, url: str, max_retries: int = 3) -> Url:
        # Generate a unique short code for the URL
        short_code = self.url_shortener_service.generate_short_code(
            settings.SHORT_CODE_LENGTH
        )
        # Create Url object with the input URL
        url_entity = Url(url=url, short_code=short_code)
        # Validate input URL is a valid URL
        if not url_entity.is_valid_url():
            raise InvalidUrlException(
                f"URL {url_entity.url} is not at expected format. URL should start with either http or https."
            )
        # Insert the Url object in the database
        try:
            created_url_entity = await self.url_repository.create(url_entity)
            return created_url_entity
        except DuplicateRecordError as e:
            if max_retries > 0:
                max_retries -= 1
                return await self.execute(url, max_retries)
            raise DuplicateRecordError(
                "Unable to generate unique short code. Please try again."
            ) from e
        except UnexpectedDatabaseError as e:
            raise UnexpectedDatabaseError(
                f"Unexpected error during URL shortening for {url}. Please try again."
            ) from e
