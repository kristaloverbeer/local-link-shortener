from fastapi import FastAPI

from app.infrastructure.middlewares.logging_middleware import RequestLoggingMiddleware
from app.routers.v1 import shortener

app = FastAPI()

app.include_router(shortener.router)

app.add_middleware(RequestLoggingMiddleware)


@app.get("/")
async def read_root():
    return {"message": "Welcome to the Local Link Shortener!"}


@app.get("/health")
async def health_check():
    return {"status": "ok"}
