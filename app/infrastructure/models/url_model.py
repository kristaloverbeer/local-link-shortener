from sqlmodel import DateTime, SQLModel, Field
from uuid import UUID, uuid4
from datetime import datetime, timezone


class UrlModel(SQLModel, table=True):
    __tablename__: str = "urls"  # type: ignore

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    url: str = Field(nullable=False)
    short_code: str = Field(nullable=False, unique=True, index=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),  # type: ignore
        nullable=False,
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),  # type: ignore
        nullable=False,
    )
    click_count: int = Field(default=0, nullable=False)
