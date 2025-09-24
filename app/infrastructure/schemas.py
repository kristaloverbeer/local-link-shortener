from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, HttpUrl


class UrlRequest(BaseModel):
    url: HttpUrl


class UrlResponse(BaseModel):
    id: UUID
    url: str
    short_code: str
    created_at: datetime
    updated_at: datetime
    click_count: int
