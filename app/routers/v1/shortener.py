import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse

from app.application.exceptions import DuplicateRecordError, InvalidUrlException
from app.application.use_cases.redirect_url_use_case import RedirectUrlUseCase
from app.application.use_cases.shorten_url_use_case import ShortenUrlUseCase
from app.infrastructure.di.container import (
    get_redirect_url_use_case,
    get_shorten_url_use_case,
)
from app.infrastructure.schemas import UrlRequest, UrlResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["shortener"])


@router.get("/{short_code}")
async def redirect(
    short_code: str,
    redirect_url_use_case: RedirectUrlUseCase = Depends(get_redirect_url_use_case),
):
    try:
        url_entity, redirect = await redirect_url_use_case.execute(short_code)
        if not url_entity:
            return JSONResponse(status_code=404, content={"error": "URL not found"})
        if not redirect:
            return JSONResponse(status_code=200, content=url_entity.model_dump())
        return RedirectResponse(status_code=302, url=url_entity.url)
    except Exception as e:
        logger.error(f"Failed to handle redirect for {short_code}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/shorten", response_model=UrlResponse)
async def shorten_url(
    url: UrlRequest,
    shorten_url_use_case: ShortenUrlUseCase = Depends(get_shorten_url_use_case),
):
    try:
        url_entity = await shorten_url_use_case.execute(str(url.url))
        return url_entity
    except InvalidUrlException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DuplicateRecordError:
        raise HTTPException(
            status_code=409, detail="Could not generate unique short code"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
