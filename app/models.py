from sqlmodel import DateTime, SQLModel, Field
from uuid import UUID, uuid4
from datetime import datetime, timezone

class UrlModel(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    url: str = Field(nullable=False)
    shortened_url: str = Field(nullable=False, unique=True, index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_type=DateTime(timezone=True), nullable=False) # type: ignore
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), sa_type=DateTime(timezone=True), nullable=False) # type: ignore
