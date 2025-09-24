from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities.task import Task, TaskStatus


class TaskRepositoryInterface(ABC):
    """Repository interface for task management"""

    @abstractmethod
    async def create(self, task: Task) -> Task:
        """Create a new task"""
        pass

    @abstractmethod
    async def get_by_id(self, task_id: UUID) -> Task | None:
        """Get task by ID"""
        pass

    @abstractmethod
    async def update(self, task: Task) -> Task:
        """Update existing task"""
        pass

    @abstractmethod
    async def delete(self, task_id: UUID) -> bool:
        """Delete task by ID"""
        pass

    @abstractmethod
    async def find_by_status(self, status: TaskStatus, limit: int = 100) -> list[Task]:
        """Find tasks by status"""
        pass

    @abstractmethod
    async def find_pending_tasks(self, limit: int = 10) -> list[Task]:
        """Find tasks ready for processing"""
        pass

    @abstractmethod
    async def find_stale_processing_tasks(
        self, timeout_minutes: int = 30
    ) -> list[Task]:
        """Find tasks that have been processing for too long"""
        pass
