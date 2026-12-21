from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.services.auth_service import get_current_user
from app.services.stats_service import create_machine, get_dashboard, get_history

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get(
    "/summary",
    summary="Сводка по всем машинам",
    description=(
        "Возвращает агрегированную сводку по всем машинам: "
        "количество, последние метрики, средние значения. "
        "Данные запрашиваются у `backend`-сервиса; при недоступности "
        "backend'а возвращается 502."
    ),
    response_model=dict,
    responses={
        status.HTTP_200_OK: {
            "description": "Сводка получена",
            "content": {
                "application/json": {
                    "example": {
                        "machines_total": 3,
                        "machines_online": 2,
                        "avg_cpu_percent": 23.5,
                        "avg_ram_percent": 41.2,
                        "avg_disk_percent": 67.8,
                        "updated_at": "2024-01-01T12:00:00Z",
                    }
                }
            },
        },
        status.HTTP_401_UNAUTHORIZED: {"description": "Не авторизован"},
        status.HTTP_502_BAD_GATEWAY: {
            "description": "Backend недоступен или вернул ошибку"
        },
    },
)
async def summary(_: str = Depends(get_current_user)) -> dict:
    """Возвращает сводку по всем машинам из backend-сервиса."""
    try:
        return await get_dashboard()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"Backend request failed: {exc}"
        ) from exc


@router.get(
    "/history/{machine_id}",
    summary="История метрик машины",
    description=(
        "Возвращает последние `limit` метрик указанной машины. "
        "Данные запрашиваются у `backend`-сервиса; при недоступности "
        "backend'а возвращается 502."
    ),
    response_model=list[dict],
    responses={
        status.HTTP_200_OK: {
            "description": "История метрик",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "created_at": "2024-01-01T12:00:00Z",
                            "cpu_percent": 23.5,
                            "ram_percent": 41.2,
                            "disk_percent": 67.8,
                        },
                        {
                            "created_at": "2024-01-01T11:55:00Z",
                            "cpu_percent": 21.0,
                            "ram_percent": 40.1,
                            "disk_percent": 67.8,
                        },
                    ]
                }
            },
        },
        status.HTTP_401_UNAUTHORIZED: {"description": "Не авторизован"},
        status.HTTP_404_NOT_FOUND: {"description": "Машина не найдена"},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный параметр limit"
        },
        status.HTTP_502_BAD_GATEWAY: {
            "description": "Backend недоступен или вернул ошибку"
        },
    },
)
async def history(
    machine_id: int = Path(..., ge=1, description="ID машины"),
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
        description="Сколько последних записей вернуть (1–1000)",
    ),
    _: str = Depends(get_current_user),
) -> list[dict]:
    """Возвращает историю метрик машины из backend-сервиса."""
    try:
        return await get_history(machine_id, limit)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"Backend request failed: {exc}"
        ) from exc


class MachineRegister(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    hostname: str | None = Field(default=None, max_length=255)
    os_info: str | None = Field(default=None, max_length=255)


@router.post(
    "/machines",
    summary="Зарегистрировать машину",
    description=(
        "Регистрирует новую машину в backend-сервисе. "
        "Требуется аутентификация."
    ),
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_201_CREATED: {"description": "Машина зарегистрирована"},
        status.HTTP_401_UNAUTHORIZED: {"description": "Не авторизован"},
        status.HTTP_502_BAD_GATEWAY: {
            "description": "Backend недоступен или вернул ошибку"
        },
    },
)
async def register_machine(
    payload: MachineRegister, _: str = Depends(get_current_user)
) -> dict:
    """Регистрирует машину через backend-сервис."""
    try:
        return await create_machine(
            name=payload.name,
            hostname=payload.hostname,
            os_info=payload.os_info,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"Backend request failed: {exc}"
        ) from exc
