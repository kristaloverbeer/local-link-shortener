from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlmodel import JSON, DateTime, Field, SQLModel, Text


class TaskModel(SQLModel, table=True):
    """SQLAlchemy model for async tasks"""

    __tablename__: str = "tasks"  # type: ignore

    id: UUID = Field(primary_key=True)
    task_type: str = Field(nullable=False, index=True)
    status: str = Field(nullable=False, index=True)  # TaskStatus enum as string
    input_data: dict = Field(sa_type=JSON, nullable=False)  # type: ignore
    result_data: Optional[dict] = Field(sa_type=JSON, nullable=True)  # type: ignore
    error_message: Optional[str] = Field(sa_type=Text, nullable=True)
    created_at: datetime = Field(
        sa_type=DateTime(timezone=True),  # type: ignore
        nullable=False,
        index=True,
    )
    updated_at: datetime = Field(
        sa_type=DateTime(timezone=True),  # type: ignore
        nullable=False,
    )
    completed_at: Optional[datetime] = Field(
        sa_type=DateTime(timezone=True),  # type: ignore
        nullable=True,
    )
    retry_count: int = Field(default=0, nullable=False)
    max_retries: int = Field(default=3, nullable=False)
