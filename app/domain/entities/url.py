from datetime import datetime, timezone
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Url(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    url: str
    short_code: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    click_count: int = 0

    def is_valid_url(self) -> bool:
        return self.url.startswith(("http://", "https://"))

    def increment_click_count(self) -> None:
        self.click_count += 1
        self.updated_at = datetime.now(timezone.utc)
