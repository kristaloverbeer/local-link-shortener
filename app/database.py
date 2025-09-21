from typing import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.config import settings

class DatabaseManager:
    """
    Async database manager for SQLModel with PostgreSQL support.
    Handles connection management, session creation, and basic CRUD operations.
    """
    
    def __init__(self):
        self.database_url = settings.async_database_url
        self.async_engine = self._create_async_engine()
        self.async_session_maker = async_sessionmaker(
            bind=self.async_engine,
            class_=AsyncSession,
            expire_on_commit=False
        )
    
    def _create_async_engine(self):
        """
        Create async SQLAlchemy engine with appropriate configuration.
        """
        return create_async_engine(
            self.database_url,
            pool_size=settings.pool_size,
            max_overflow=settings.max_overflow,
            pool_pre_ping=settings.pool_pre_ping,
            echo=settings.echo,
        )
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Get async database session with automatic cleanup.
        
        Usage:
            async with db_manager.get_session() as session:
                # Your database operations here
                pass
        """
        async with self.async_session_maker() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    
    async def execute_in_transaction(self, operation, *args, **kwargs):
        """
        Execute an operation within a transaction.
        Automatically commits on success, rolls back on error.
        
        Args:
            operation: Async function that takes session as first parameter
            *args, **kwargs: Additional arguments to pass to the operation
        
        Returns:
            Result of the operation
        """
        async with self.get_session() as session:
            try:
                result = await operation(session, *args, **kwargs)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise
    
    async def close(self):
        """
        Close the database engine.
        Should be called during application shutdown.
        """
        await self.async_engine.dispose()


# Global database manager instance
db_manager = DatabaseManager()


# FastAPI dependency for getting database session
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency to get database session.
    
    Usage in FastAPI routes:
        @app.get("/items/")
        async def read_items(session: AsyncSession = Depends(get_db_session)):
            # Your database operations here
            pass
    """
    async with db_manager.get_session() as session:
        yield session
