import logging
from typing import Any

from app.application.exceptions import DuplicateRecordError, InvalidUrlException
from app.application.use_cases.shorten_url_use_case import ShortenUrlUseCase
from app.domain.commands.base import BaseCommand, CommandHandlerInterface
from app.domain.commands.shorten_url_command import ShortenUrlCommand

logger = logging.getLogger(__name__)


class ShortenUrlCommandHandler(CommandHandlerInterface):
    """Handler for processing URL shortening commands"""

    def __init__(self, shorten_url_use_case: ShortenUrlUseCase):
        self.shorten_url_use_case = shorten_url_use_case

    async def handle(self, command: BaseCommand) -> dict[str, Any]:
        """Handle URL shortening command"""
        if not isinstance(command, ShortenUrlCommand):
            raise ValueError(f"Expected ShortenUrlCommand, got {type(command)}")

        try:
            logger.info(
                f"Processing URL shortening command {command.id} for URL: {command.url[:50]}..."
            )

            # Use the existing synchronous use case for actual processing
            url_entity = await self.shorten_url_use_case.execute(command.url)

            result = {
                "id": str(url_entity.id),
                "url": url_entity.url,
                "short_code": url_entity.short_code,
                "created_at": url_entity.created_at.isoformat(),
                "click_count": url_entity.click_count,
            }

            logger.info(f"Successfully processed URL shortening command {command.id}")
            return result

        except (InvalidUrlException, DuplicateRecordError) as e:
            logger.error(
                f"Failed to process URL shortening command {command.id}: {str(e)}"
            )
            raise
        except Exception as e:
            logger.error(
                f"Unexpected error processing URL shortening command {command.id}: {str(e)}"
            )
            raise

    def get_command_type(self) -> str:
        """Get command type this handler processes"""
        return "shorten_url"
