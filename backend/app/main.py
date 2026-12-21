from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import settings

# Импорт нужен, чтобы SQLAlchemy зарегистрировал модели в metadata.
from app import models  # noqa: F401

tags_metadata = [
    {
        "name": "metrics",
        "description": "Операции с метриками: сохранение и получение истории.",
    },
    {
        "name": "machines",
        "description": "Управление списком машин и доступ к последним метрикам.",
    },
]

@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(
    title="Linux Monitoring – Backend API",
    description="Сервис хранения и выдачи метрик мониторинга Linux-серверов.",
    version="0.1.0",
    openapi_tags=tags_metadata,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "backend"}
