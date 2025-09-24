#!/usr/bin/env python3
"""
Background worker for processing URL shortening tasks from Redis queue.

Usage:
    python -m app.workers.url_shortener_worker

This worker:
1. Connects to Redis queue
2. Polls for pending commands
3. Processes commands using appropriate handlers
4. Updates task status in database
5. Marks commands as completed/failed in queue
"""

import asyncio
import logging
import signal
import sys
from typing import Dict

from app.application.handlers.shorten_url_command_handler import (
    ShortenUrlCommandHandler,
)
from app.config import settings
from app.infrastructure.database import db_manager
from app.infrastructure.queue.redis_queue import RedisConnectionManager, RedisQueue
from app.infrastructure.repositories.sql_task_repository import SqlTaskRepository

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class UrlShortenerWorker:
    """Background worker for processing URL shortening commands"""

    def __init__(self):
        self.running = False
        self.redis_manager: RedisConnectionManager | None = None
        self.redis_queue: RedisQueue | None = None
        self.task_repository: SqlTaskRepository | None = None
        self.command_handlers: Dict[str, object] = {}

    async def setup(self):
        """Setup worker dependencies"""
        logger.info("Setting up URL shortener worker...")

        # 1. Create Redis connection and queue
        self.redis_manager = RedisConnectionManager(settings.redis_url)
        redis_client = await self.redis_manager.get_redis_client()
        self.redis_queue = RedisQueue(redis_client)

        # 2. Test Redis connection
        if not await self.redis_manager.ping():
            raise ConnectionError("Failed to connect to Redis")

        # 3. Setup database connection (will be created per session)
        # Test database connection
        async with db_manager.get_session() as session:
            logger.info("Database connection successful")

        # 4. Initialize command handlers
        async with db_manager.get_session() as session:
            # We'll create fresh handlers for each command to avoid session issues
            logger.info("Command handlers ready for initialization per command")

        logger.info("Worker setup complete")

    async def start(self):
        """Start the worker"""
        logger.info("Starting URL shortener worker...")
        self.running = True
        
        # Setup signal handlers for graceful shutdown
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, self._signal_handler)
        
        try:
            await self.setup()
            logger.info("Worker is ready to process commands")
            
            # Main processing loop
            while self.running:
                try:
                    await self._process_next_command()
                    await asyncio.sleep(1)  # Brief pause between polls
                    
                except Exception as e:
                    logger.error(f"Error in worker main loop: {str(e)}")
                    await asyncio.sleep(5)  # Longer pause on errors
                    
        except Exception as e:
            logger.error(f"Worker setup failed: {str(e)}")
            self.running = False
            raise
        
        logger.info("Worker main loop ended")

    async def _process_next_command(self):
        """Process the next available command from queue"""
        if not self.redis_queue:
            return

        try:
            # Dequeue command with timeout
            command = await self.redis_queue.dequeue_command(timeout=10)
            
            if not command:
                logger.debug("No commands available in queue")
                return  # No commands available

            logger.info(
                f"Processing command {command.id} of type {command.command_type}"
            )

            # Process within a database session
            async with db_manager.get_session() as session:
                # Create fresh repository and handler instances
                task_repository = SqlTaskRepository(session)

                # Get corresponding task
                task = await task_repository.get_by_id(command.task_id)
                if not task:
                    logger.error(f"Task {command.task_id} not found")
                    await self.redis_queue.mark_command_failed(
                        command, f"Task {command.task_id} not found"
                    )
                    return

                # Mark task as processing
                task.mark_as_processing()
                await task_repository.update(task)
                await session.commit()

                try:
                    # Get handler for command type
                    handler = await self._get_command_handler(
                        command.command_type, session
                    )
                    if not handler:
                        raise ValueError(
                            f"No handler for command type: {command.command_type}"
                        )

                    # Process command
                    result = await handler.handle(command)

                    # Mark task as completed
                    task.mark_as_completed(result)
                    await task_repository.update(task)
                    await session.commit()

                    # Mark command as completed in queue
                    await self.redis_queue.mark_command_completed(command)

                    logger.info(f"Successfully processed command {command.id}")

                except Exception as processing_error:
                    # Mark task as failed
                    error_msg = str(processing_error)
                    task.mark_as_failed(error_msg)
                    await task_repository.update(task)
                    await session.commit()

                    # Mark command as failed in queue
                    await self.redis_queue.mark_command_failed(command, error_msg)

                    logger.error(f"Failed to process command {command.id}: {error_msg}")

        except Exception as e:
            logger.error(f"Unexpected error in command processing: {str(e)}")

    async def _get_command_handler(self, command_type: str, session):
        """Get handler for command type"""
        if command_type == "shorten_url":
            # Create dependencies manually
            from app.application.use_cases.shorten_url_use_case import ShortenUrlUseCase
            from app.domain.services.url_shortener_service import UrlShortenerService
            from app.infrastructure.repositories.sql_url_repository import (
                SqlUrlRepository,
            )

            url_repository = SqlUrlRepository(session)
            url_shortener_service = UrlShortenerService()
            shorten_url_use_case = ShortenUrlUseCase(
                url_repository, url_shortener_service
            )

            return ShortenUrlCommandHandler(shorten_url_use_case)
        else:
            return None

    async def stop(self):
        """Stop the worker gracefully"""
        logger.info("Stopping URL shortener worker...")
        self.running = False

        # Close Redis connection
        if self.redis_manager:
            await self.redis_manager.close()

        logger.info("Worker stopped")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.running = False


async def main():
    """Main worker entry point"""
    worker = UrlShortenerWorker()

    try:
        await worker.start()
    except KeyboardInterrupt:
        logger.info("Received KeyboardInterrupt")
    finally:
        await worker.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker interrupted")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Worker failed: {str(e)}")
        sys.exit(1)
