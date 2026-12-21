from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, Field

from app.services.auth_service import get_current_user
from app.services.stats_service import create_machine, get_dashboard, get_history

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
async def summary(_: str = Depends(get_current_user)) -> dict:
    try:
        return await get_dashboard()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502, detail=f"Backend request failed: {exc}"
        ) from exc


@router.get("/history/{machine_id}")
async def history(
    machine_id: int,
    limit: int = Query(default=100, ge=1, le=1000),
    _: str = Depends(get_current_user),
) -> list[dict]:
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
