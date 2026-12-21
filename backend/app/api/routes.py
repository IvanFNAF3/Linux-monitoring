from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Machine, Metric
from app.schemas.metric import MachineIn, MachineOut, MetricIn, MetricOut

router = APIRouter(prefix="/api/v1")


# ---------------------------------------------------------------------------
# POST /api/v1/metrics — приём метрики от агента
# ---------------------------------------------------------------------------
@router.post(
    "/metrics",
    response_model=MetricOut,
    status_code=status.HTTP_201_CREATED,
    tags=["metrics"],
    summary="Сохранить метрику",
    description=(
        "Принимает метрику от агента мониторинга и сохраняет её в БД. "
        "Если машина с указанным `machine_name` ещё не зарегистрирована — "
        "она создаётся автоматически. Поля `hostname` и `os_info` "
        "обновляются, если переданы."
    ),
    responses={
        status.HTTP_201_CREATED: {"description": "Метрика сохранена"},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных"
        },
    },
)
def ingest_metric(payload: MetricIn, db: Session = Depends(get_db)) -> Metric:
    machine = db.scalar(select(Machine).where(Machine.name == payload.machine_name))
    if machine is None:
        machine = Machine(
            name=payload.machine_name,
            hostname=payload.hostname,
            os_info=payload.os_info,
        )
        db.add(machine)

    if payload.hostname:
        machine.hostname = payload.hostname
    if payload.os_info:
        machine.os_info = payload.os_info
    machine.last_seen_at = datetime.now(timezone.utc)

    db.flush()

    metric = Metric(
        machine_id=machine.id,
        cpu_percent=payload.cpu_percent,
        ram_percent=payload.ram_percent,
        disk_percent=payload.disk_percent,
        created_at=payload.created_at or datetime.now(timezone.utc),
    )
    db.add(metric)
    db.commit()
    db.refresh(metric)
    return metric


# ---------------------------------------------------------------------------
# GET /api/v1/machines — список всех машин
# ---------------------------------------------------------------------------
@router.get(
    "/machines",
    response_model=list[MachineOut],
    tags=["machines"],
    summary="Список машин",
    description="Возвращает все зарегистрированные машины, "
                "отсортированные по имени.",
    responses={
        status.HTTP_200_OK: {"description": "Список машин"},
    },
)
def list_machines(db: Session = Depends(get_db)) -> list[Machine]:
    return list(db.scalars(select(Machine).order_by(Machine.name)))


# ---------------------------------------------------------------------------
# POST /api/v1/machines — зарегистрировать машину вручную
# ---------------------------------------------------------------------------
@router.post(
    "/machines",
    response_model=MachineOut,
    status_code=status.HTTP_201_CREATED,
    tags=["machines"],
    summary="Зарегистрировать машину",
    description=(
        "Создаёт машину с указанным именем, если она ещё не существует. "
        "Если машина с таким именем уже есть — возвращает существующую запись. "
        "Поля `hostname` и `os_info` обновляются, если переданы."
    ),
    responses={
        status.HTTP_201_CREATED: {"description": "Машина зарегистрирована"},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Ошибка валидации входных данных"
        },
    },
)
def create_machine(payload: MachineIn, db: Session = Depends(get_db)) -> Machine:
    machine = db.scalar(select(Machine).where(Machine.name == payload.name))
    if machine is None:
        machine = Machine(
            name=payload.name,
            hostname=payload.hostname,
            os_info=payload.os_info,
        )
        db.add(machine)
        db.flush()

    if payload.hostname is not None:
        machine.hostname = payload.hostname
    if payload.os_info is not None:
        machine.os_info = payload.os_info
    db.commit()
    db.refresh(machine)
    return machine


# ---------------------------------------------------------------------------
# GET /api/v1/machines/{machine_id} — одна машина
# ---------------------------------------------------------------------------
@router.get(
    "/machines/{machine_id}",
    response_model=MachineOut,
    tags=["machines"],
    summary="Получить машину по ID",
    description="Возвращает одну машину по её идентификатору. "
                "Если машина не найдена — 404.",
    responses={
        status.HTTP_200_OK: {"description": "Машина найдена"},
        status.HTTP_404_NOT_FOUND: {"description": "Machine not found"},
    },
)
def get_machine(
    machine_id: int = Path(..., ge=1, description="ID машины"),
    db: Session = Depends(get_db),
) -> Machine:
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    return machine


# ---------------------------------------------------------------------------
# GET /api/v1/machines/{machine_id}/latest — последняя метрика
# ---------------------------------------------------------------------------
@router.get(
    "/machines/{machine_id}/latest",
    response_model=MetricOut | None,
    tags=["metrics"],
    summary="Последняя метрика машины",
    description=(
        "Возвращает самую свежую метрику для указанной машины "
        "(сортировка по `created_at` по убыванию). Если машина не найдена — 404. "
        "Если машина есть, но метрик ещё нет — возвращается `null`."
    ),
    responses={
        status.HTTP_200_OK: {
            "description": "Последняя метрика или null",
        },
        status.HTTP_404_NOT_FOUND: {"description": "Machine not found"},
    },
)
def get_latest_metric(
    machine_id: int = Path(..., ge=1, description="ID машины"),
    db: Session = Depends(get_db),
) -> Metric | None:
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")

    return db.scalar(
        select(Metric)
        .where(Metric.machine_id == machine_id)
        .order_by(Metric.created_at.desc())
        .limit(1)
    )


# ---------------------------------------------------------------------------
# GET /api/v1/machines/{machine_id}/metrics — история метрик
# ---------------------------------------------------------------------------
@router.get(
    "/machines/{machine_id}/metrics",
    response_model=list[MetricOut],
    tags=["metrics"],
    summary="История метрик машины",
    description=(
        "Возвращает последние `limit` метрик машины "
        "(сортировка по `created_at` по убыванию). "
        "Если машина не найдена — 404."
    ),
    responses={
        status.HTTP_200_OK: {"description": "Список метрик"},
        status.HTTP_404_NOT_FOUND: {"description": "Machine not found"},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Некорректный параметр limit"
        },
    },
)
def get_metric_history(
    machine_id: int = Path(..., ge=1, description="ID машины"),
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
        description="Сколько последних записей вернуть (1–1000)",
    ),
    db: Session = Depends(get_db),
) -> list[Metric]:
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")

    return list(
        db.scalars(
            select(Metric)
            .where(Metric.machine_id == machine_id)
            .order_by(Metric.created_at.desc())
            .limit(limit)
        )
    )