from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.exceptions import register_exception_handlers

app = FastAPI(
    title="FastAPI Auth Boilerplate",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
register_exception_handlers(app)


@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}
