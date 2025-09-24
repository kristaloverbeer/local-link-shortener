import json
import logging
from typing import Any, Dict, Optional
from uuid import UUID

import redis.asyncio as redis
from redis.asyncio.client import Redis

from app.domain.commands.base import BaseCommand
from app.domain.commands.shorten_url_command import ShortenUrlCommand

logger = logging.getLogger(__name__)


class RedisQueue:
    """Redis-based async task queue"""

    def __init__(self, redis_client: Redis, queue_name: str = "url_shortener_queue"):
        self.redis = redis_client
        self.queue_name = queue_name
        self.processing_queue = f"{queue_name}:processing"
        self.failed_queue = f"{queue_name}:failed"

    async def enqueue_command(self, command: BaseCommand, priority: int = 0) -> str:
        """Enqueue a command for processing"""
        try:
            command_data = {
                "command": command.to_dict(),
                "priority": priority,
                "enqueued_at": str(command.id) if hasattr(command, "id") else str(UUID()),
            }

            # Use Redis sorted set for priority queue
            score = -priority  # Higher priority = lower score (processed first)
            task_id = str(command_data["enqueued_at"])

            await self.redis.zadd(self.queue_name, {json.dumps(command_data): score})

            logger.info(
                f"Enqueued command {command.command_type} with task ID {task_id}"
            )
            return task_id

        except Exception as e:
            logger.error(f"Failed to enqueue command: {str(e)}")
            raise

    async def dequeue_command(self, timeout: int = 10) -> Optional[BaseCommand]:
        """Dequeue the next command for processing"""
        try:
            # Use blocking pop with timeout
            result = await self.redis.bzpopmin(self.queue_name, timeout=timeout)

            if not result:
                return None

            queue_name, command_json, score = result
            command_data = json.loads(command_json)

            # Move to processing queue
            await self.redis.zadd(self.processing_queue, {command_json: score})

            # Convert back to command object
            command_dict = command_data["command"]
            command = self._deserialize_command(command_dict)

            logger.info(f"Dequeued command {command.command_type}")
            return command

        except Exception as e:
            logger.error(f"Failed to dequeue command: {str(e)}")
            return None

    async def mark_command_completed(self, command: BaseCommand) -> None:
        """Mark a command as completed and remove from processing queue"""
        try:
            # Find and remove from processing queue
            processing_items = await self.redis.zrange(
                self.processing_queue, 0, -1, withscores=True
            )

            for item_json, score in processing_items:
                item_data = json.loads(item_json)
                if item_data["command"]["id"] == str(command.id):
                    await self.redis.zrem(self.processing_queue, item_json)
                    logger.info(f"Marked command {command.id} as completed")
                    break

        except Exception as e:
            logger.error(f"Failed to mark command as completed: {str(e)}")

    async def mark_command_failed(self, command: BaseCommand, error: str) -> None:
        """Mark a command as failed"""
        try:
            # Find in processing queue
            processing_items = await self.redis.zrange(
                self.processing_queue, 0, -1, withscores=True
            )

            for item_json, score in processing_items:
                item_data = json.loads(item_json)
                if item_data["command"]["id"] == str(command.id):
                    # Remove from processing
                    await self.redis.zrem(self.processing_queue, item_json)

                    # Add error info and move to failed queue
                    item_data["error"] = error
                    item_data["failed_at"] = str(UUID())

                    await self.redis.zadd(
                        self.failed_queue, {json.dumps(item_data): score}
                    )

                    logger.error(f"Marked command {command.id} as failed: {error}")
                    break

        except Exception as e:
            logger.error(f"Failed to mark command as failed: {str(e)}")

    async def get_queue_stats(self) -> Dict[str, int]:
        """Get queue statistics"""
        try:
            pending_count = await self.redis.zcard(self.queue_name)
            processing_count = await self.redis.zcard(self.processing_queue)
            failed_count = await self.redis.zcard(self.failed_queue)

            return {
                "pending": pending_count,
                "processing": processing_count,
                "failed": failed_count,
            }
        except Exception as e:
            logger.error(f"Failed to get queue stats: {str(e)}")
            return {"pending": 0, "processing": 0, "failed": 0}

    def _deserialize_command(self, command_dict: Dict[str, Any]) -> BaseCommand:
        """Convert dictionary back to command object"""
        command_type = command_dict.get("command_type")

        if command_type == "shorten_url":
            return ShortenUrlCommand.from_dict(command_dict)
        else:
            raise ValueError(f"Unknown command type: {command_type}")


class RedisConnectionManager:
    """Manages Redis connections"""

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self._redis_client: Optional[Redis] = None

    async def get_redis_client(self) -> Redis:
        """Get Redis client instance"""
        if self._redis_client is None:
            self._redis_client = redis.from_url(self.redis_url, decode_responses=True)

        return self._redis_client

    async def close(self) -> None:
        """Close Redis connection"""
        if self._redis_client:
            await self._redis_client.close()
            self._redis_client = None

    async def ping(self) -> bool:
        """Test Redis connection"""
        try:
            client = await self.get_redis_client()
            await client.ping()
            return True
        except Exception as e:
            logger.error(f"Redis ping failed: {str(e)}")
            return False


# Global Redis connection manager - will be initialized with settings
redis_manager: Optional[RedisConnectionManager] = None
