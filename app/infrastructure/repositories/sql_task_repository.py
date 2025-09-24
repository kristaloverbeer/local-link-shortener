import logging
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.domain.entities.task import Task, TaskStatus
from app.domain.repositories.task_repository import TaskRepositoryInterface
from app.infrastructure.models.task_model import TaskModel

logger = logging.getLogger(__name__)


class SqlTaskRepository(TaskRepositoryInterface):
    """SQL implementation of task repository"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, task: Task) -> Task:
        """Create a new task"""
        task_model = self._to_model(task)
        try:
            self.session.add(task_model)
            await self.session.flush()
            await self.session.refresh(task_model)
            return self._to_domain(task_model)
        except Exception as e:
            logger.error(f"Failed to create task: {str(e)}")
            raise

    async def get_by_id(self, task_id: UUID) -> Optional[Task]:
        """Get task by ID"""
        try:
            result = await self.session.execute(
                select(TaskModel).where(TaskModel.id == task_id)
            )
            task_model = result.scalar_one_or_none()
            return self._to_domain(task_model) if task_model else None
        except Exception as e:
            logger.error(f"Failed to get task by ID {task_id}: {str(e)}")
            raise

    async def update(self, task: Task) -> Task:
        """Update existing task"""
        try:
            # Fetch existing model
            result = await self.session.execute(
                select(TaskModel).where(TaskModel.id == task.id)
            )
            task_model = result.scalar_one_or_none()

            if not task_model:
                raise ValueError(f"Task with id {task.id} not found")

            # Update fields
            task_model.status = task.status.value
            task_model.result_data = task.result_data
            task_model.error_message = task.error_message
            task_model.updated_at = task.updated_at
            task_model.completed_at = task.completed_at
            task_model.retry_count = task.retry_count

            self.session.add(task_model)
            await self.session.flush()
            await self.session.refresh(task_model)

            return self._to_domain(task_model)
        except Exception as e:
            logger.error(f"Failed to update task {task.id}: {str(e)}")
            raise

    async def delete(self, task_id: UUID) -> bool:
        """Delete task by ID"""
        try:
            result = await self.session.execute(
                select(TaskModel).where(TaskModel.id == task_id)
            )
            task_model = result.scalar_one_or_none()

            if not task_model:
                return False

            await self.session.delete(task_model)
            await self.session.flush()
            return True
        except Exception as e:
            logger.error(f"Failed to delete task {task_id}: {str(e)}")
            raise

    async def find_by_status(self, status: TaskStatus, limit: int = 100) -> List[Task]:
        """Find tasks by status"""
        try:
            result = await self.session.execute(
                select(TaskModel)
                .where(TaskModel.status == status.value)
                .order_by(TaskModel.created_at.desc())
                .limit(limit)
            )
            task_models = result.scalars().all()
            return [self._to_domain(model) for model in task_models]
        except Exception as e:
            logger.error(f"Failed to find tasks by status {status}: {str(e)}")
            raise

    async def find_pending_tasks(self, limit: int = 10) -> List[Task]:
        """Find tasks ready for processing"""
        try:
            result = await self.session.execute(
                select(TaskModel)
                .where(TaskModel.status == TaskStatus.PENDING.value)
                .order_by(TaskModel.created_at.asc())  # FIFO
                .limit(limit)
            )
            task_models = result.scalars().all()
            return [self._to_domain(model) for model in task_models]
        except Exception as e:
            logger.error(f"Failed to find pending tasks: {str(e)}")
            raise

    async def find_stale_processing_tasks(
        self, timeout_minutes: int = 30
    ) -> List[Task]:
        """Find tasks that have been processing for too long"""
        try:
            cutoff_time = datetime.now(timezone.utc) - timedelta(
                minutes=timeout_minutes
            )

            result = await self.session.execute(
                select(TaskModel).where(
                    TaskModel.status == TaskStatus.PROCESSING.value,
                    TaskModel.updated_at < cutoff_time,
                )
            )
            task_models = result.scalars().all()
            return [self._to_domain(model) for model in task_models]
        except Exception as e:
            logger.error(f"Failed to find stale processing tasks: {str(e)}")
            raise

    def _to_model(self, task: Task) -> TaskModel:
        """Convert domain entity to database model"""
        return TaskModel(
            id=task.id,
            task_type=task.task_type,
            status=task.status.value,
            input_data=task.input_data,
            result_data=task.result_data,
            error_message=task.error_message,
            created_at=task.created_at,
            updated_at=task.updated_at,
            completed_at=task.completed_at,
            retry_count=task.retry_count,
            max_retries=task.max_retries,
        )

    def _to_domain(self, task_model: TaskModel) -> Task:
        """Convert database model to domain entity"""
        return Task(
            id=task_model.id,
            task_type=task_model.task_type,
            status=TaskStatus(task_model.status),
            input_data=task_model.input_data,
            result_data=task_model.result_data,
            error_message=task_model.error_message,
            created_at=task_model.created_at,
            updated_at=task_model.updated_at,
            completed_at=task_model.completed_at,
            retry_count=task_model.retry_count,
            max_retries=task_model.max_retries,
        )
