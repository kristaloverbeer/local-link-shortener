from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """Task execution status"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(BaseModel):
    """Domain entity representing an async task"""

    id: UUID = Field(default_factory=uuid4)
    task_type: str
    status: TaskStatus = TaskStatus.PENDING
    input_data: Dict[str, Any]
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3

    def mark_as_processing(self) -> None:
        """Mark task as currently being processed"""
        self.status = TaskStatus.PROCESSING
        self.updated_at = datetime.now(timezone.utc)

    def mark_as_completed(self, result_data: Dict[str, Any]) -> None:
        """Mark task as successfully completed"""
        self.status = TaskStatus.COMPLETED
        self.result_data = result_data
        self.completed_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)

    def mark_as_failed(self, error_message: str) -> None:
        """Mark task as failed"""
        self.status = TaskStatus.FAILED
        self.error_message = error_message
        self.updated_at = datetime.now(timezone.utc)

    def increment_retry(self) -> None:
        """Increment retry count"""
        self.retry_count += 1
        self.updated_at = datetime.now(timezone.utc)

    def can_retry(self) -> bool:
        """Check if task can be retried"""
        return self.retry_count < self.max_retries and self.status == TaskStatus.FAILED

    def is_pending(self) -> bool:
        """Check if task is pending processing"""
        return self.status == TaskStatus.PENDING

    def is_processing(self) -> bool:
        """Check if task is currently being processed"""
        return self.status == TaskStatus.PROCESSING

    def is_completed(self) -> bool:
        """Check if task completed successfully"""
        return self.status == TaskStatus.COMPLETED

    def is_failed(self) -> bool:
        """Check if task has failed"""
        return self.status == TaskStatus.FAILED
