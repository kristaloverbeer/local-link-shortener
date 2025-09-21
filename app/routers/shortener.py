from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, RedirectResponse
from app.crud import UrlRepository
from app.database import get_db_session
from app.models import UrlModel
from app.schemas import InputUrl

router = APIRouter(prefix="/api/v1", tags=["v1", "shortener"])

@router.get("/{short_code}")
async def redirect(short_code: str, session=Depends(get_db_session)):
    url_repository = UrlRepository(session)
    url_record = await url_repository.get_by_shortened_url(short_code)
    if not url_record:
        return JSONResponse(content={"error": "URL not found"}, status_code=404)
    return RedirectResponse(url=url_record.url)
    # return JSONResponse(content={"short_code": short_code})


@router.post("/shorten", response_model=UrlModel)
async def shorten_url(url: InputUrl, session=Depends(get_db_session)):
    # Cast HttpURL to string to store in database
    url_to_shorten = {"url": str(url.url)}
    url_repository = UrlRepository(session)
    new_url = await url_repository.create(url_to_shorten)
    return new_url
