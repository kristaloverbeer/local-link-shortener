from fastapi import FastAPI

from app.infrastructure.middlewares.logging_middleware import RequestLoggingMiddleware
from app.routers.v1 import shortener as v1_shortener
from app.routers.v2 import shortener as v2_shortener

app = FastAPI(
    title="Link Shortener API",
    description="URL shortening service with sync (v1) and async (v2) processing",
    version="2.0.0",
)

app.add_middleware(RequestLoggingMiddleware)

# Include both v1 (sync) and v2 (async) routers
app.include_router(v1_shortener.router)
app.include_router(v2_shortener.router)


@app.get("/")
async def read_root():
    return {"message": "Welcome to the Local Link Shortener!"}


@app.get("/health")
async def health_check():
    return {"status": "ok"}
