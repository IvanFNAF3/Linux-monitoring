from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.core.config import settings
from app.repositories import users as users_repo
from app.services.auth_service import get_password_hash

tags_metadata = [
    {"name": "dashboard", "description": "Агрегированные данные для дашборда."},
    {"name": "system",    "description": "Служебные эндпоинты (health-check и т.п.)."},
]

@asynccontextmanager
async def lifespan(_: FastAPI):
    await users_repo.create_default_user(
        username=settings.admin_username,
        password_hash=get_password_hash(settings.admin_password),
    )
    yield


app = FastAPI(
    title="Linux Monitoring – BFF API",
    description="Backend-for-Frontend: агрегирует данные из backend-сервиса "
                "и отдаёт их дашборду.",
    version="0.1.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(dashboard_router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "bff"}
