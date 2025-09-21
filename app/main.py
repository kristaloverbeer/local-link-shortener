from fastapi import FastAPI

from app.routers import shortener

app = FastAPI()

app.include_router(shortener.router)

@app.get("/")
async def read_root():
    return {"message": "Welcome to the Local Link Shortener!"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}
