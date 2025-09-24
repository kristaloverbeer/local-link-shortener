from typing import Any, Dict
from uuid import UUID

from app.domain.commands.base import BaseCommand


class ShortenUrlCommand(BaseCommand):
    """Command for async URL shortening"""

    command_type: str = "shorten_url"
    url: str
    task_id: UUID
    max_retries: int = 3

    def to_dict(self) -> Dict[str, Any]:
        """Convert command to dictionary for serialization"""
        return {
            "id": str(self.id),
            "command_type": self.command_type,
            "url": self.url,
            "task_id": str(self.task_id),
            "max_retries": self.max_retries,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShortenUrlCommand":
        """Create command from dictionary"""
        return cls(
            id=UUID(data["id"]),
            command_type=data["command_type"],
            url=data["url"],
            task_id=UUID(data["task_id"]),
            max_retries=data.get("max_retries", 3),
        )
