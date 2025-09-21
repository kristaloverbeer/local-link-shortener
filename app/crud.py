from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from app.models import UrlModel

class UrlRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, url_data: dict) -> UrlModel:
        final_url = {
            **url_data,
            "shortened_url": create_short_code()
        }
        url = UrlModel(**final_url)
        self.session.add(url)
        await self.session.commit()
        await self.session.flush()
        await self.session.refresh(url)
        return url
    
    async def get_by_shortened_url(self, shortened_url: str) -> Optional[UrlModel]:
        stmt = select(UrlModel).where(UrlModel.shortened_url == shortened_url)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_all(self, skip: int = 0, limit: int = 100) -> List[UrlModel]:
        stmt = select(UrlModel).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

# Move this function elsewhere near domain.
def create_short_code(length: int = 8) -> str:
    import string
    import random
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length)).lower()
