import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse

from app.application.exceptions import InvalidUrlException
from app.application.use_cases.redirect_url_use_case import RedirectUrlUseCase
from app.application.use_cases.v2.async_shorten_url_use_case import (
    AsyncShortenUrlUseCase,
)
from app.infrastructure.di.container import (
    get_async_shorten_url_use_case,
    get_redirect_url_use_case,
    get_redis_queue,
)
from app.infrastructure.queue.redis_queue import RedisQueue
from app.infrastructure.schemas import UrlRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v2", tags=["async-shortener"])


@router.post("/shorten")
async def async_shorten_url(
    url_request: UrlRequest,
    async_use_case: AsyncShortenUrlUseCase = Depends(get_async_shorten_url_use_case),
):
    """
    V2: Queue URL shortening for async processing
    Returns task ID for status tracking
    """
    try:
        task = await async_use_case.execute(str(url_request.url))

        task_data = {
            "task_id": str(task.id),
            "status": task.status.value,
            "message": "URL shortening task has been queued for processing",
            "created_at": task.created_at.isoformat(),
        }

        logger.info(
            f"Queued URL shortening task {task.id} for: {str(url_request.url)[:50]}..."
        )
        return JSONResponse(status_code=202, content=task_data)

    except InvalidUrlException as e:
        logger.error(f"Invalid URL provided: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to queue URL shortening task: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to queue task")


@router.get("/tasks/{task_id}")
async def get_task_status(
    task_id: UUID,
    async_use_case: AsyncShortenUrlUseCase = Depends(get_async_shorten_url_use_case),
):
    """
    V2: Get status of async URL shortening task
    """
    try:
        task = await async_use_case.get_task_status(task_id)

        task_data = {
            "task_id": str(task.id),
            "status": task.status.value,
            "task_type": task.task_type,
            "input_data": task.input_data,
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat(),
        }

        # Add result data if completed
        if task.is_completed() and task.result_data:
            task_data["result"] = task.result_data
            if task.completed_at:
                task_data["completed_at"] = task.completed_at.isoformat()

        # Add error information if failed
        elif task.is_failed() and task.error_message:
            task_data["error"] = task.error_message

        return task_data

    except ValueError:
        logger.error(f"Task {task_id} not found")
        raise HTTPException(status_code=404, detail="Task not found")
    except Exception as e:
        logger.error(f"Failed to get task status for {task_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{short_code}")
async def async_redirect(
    short_code: str,
    redirect_use_case: RedirectUrlUseCase = Depends(get_redirect_url_use_case),
):
    """
    V2: Redirect to original URL (same as V1 for now)
    Could be enhanced with async click tracking
    """
    try:
        url_entity, redirect = await redirect_use_case.execute(short_code)
        if not url_entity:
            return JSONResponse(status_code=404, content={"error": "URL not found"})
        if not redirect:
            return JSONResponse(status_code=200, content=url_entity.model_dump())
        return RedirectResponse(url=url_entity.url, status_code=302)
    except Exception as e:
        logger.error(f"Failed to handle redirect for {short_code}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/queue/stats")
async def get_queue_stats(
    redis_queue: RedisQueue = Depends(get_redis_queue),
):
    """
    V2: Get Redis queue statistics (for monitoring)
    """
    try:
        queue_stats = await redis_queue.get_queue_stats()

        stats = {
            "queue_name": redis_queue.queue_name,
            "pending_tasks": queue_stats["pending"],
            "processing_tasks": queue_stats["processing"],
            "failed_tasks": queue_stats["failed"],
            "queue_health": "healthy"
            if queue_stats["pending"] < 1000
            else "overloaded",
        }

        return stats

    except Exception as e:
        logger.error(f"Failed to get queue stats: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get queue statistics")
