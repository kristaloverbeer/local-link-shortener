import logging
from uuid import UUID

from app.application.exceptions import InvalidUrlException
from app.domain.commands.shorten_url_command import ShortenUrlCommand
from app.domain.entities.task import Task, TaskStatus
from app.domain.repositories.task_repository import TaskRepositoryInterface
from app.infrastructure.queue.redis_queue import RedisQueue

logger = logging.getLogger(__name__)


class AsyncShortenUrlUseCase:
    """Use case for async URL shortening via Redis queue"""
    
    def __init__(
        self,
        task_repository: TaskRepositoryInterface,
        redis_queue: RedisQueue,
    ):
        self.task_repository = task_repository
        self.redis_queue = redis_queue
    
    async def execute(self, url: str) -> Task:
        """
        Queue a URL shortening task for async processing.
        
        Args:
            url: The URL to shorten
            
        Returns:
            Task: The created task for tracking progress
            
        Raises:
            InvalidUrlException: If URL format is invalid
        """
        # Validate URL format early
        if not url.startswith(("http://", "https://")):
            raise InvalidUrlException(
                f"URL '{url}' is not at expected format. URL should start with either http or https."
            )
        
        # Create task for tracking
        task = Task(
            task_type="shorten_url",
            input_data={"url": url},
            status=TaskStatus.PENDING,
        )
        
        # Persist task to database
        created_task = await self.task_repository.create(task)
        
        # Create command for queue
        command = ShortenUrlCommand(
            url=url,
            task_id=created_task.id,
        )
        
        try:
            # Enqueue command for processing
            await self.redis_queue.enqueue_command(command, priority=1)
            
            logger.info(f"Enqueued URL shortening task {created_task.id} for URL: {url[:50]}...")
            return created_task
            
        except Exception as e:
            # Mark task as failed if we can't enqueue
            created_task.mark_as_failed(f"Failed to enqueue command: {str(e)}")
            await self.task_repository.update(created_task)
            
            logger.error(f"Failed to enqueue URL shortening task {created_task.id}: {str(e)}")
            raise
    
    async def get_task_status(self, task_id: UUID) -> Task:
        """Get the status of a URL shortening task"""
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")
        
        return task
