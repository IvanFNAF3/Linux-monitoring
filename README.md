# Linux Monitoring

**Linux Monitoring** — это платформа для мониторинга Linux-серверов, построенная на микросервисной архитектуре. Лёгкие bash-агенты, устанавливаемые на целевые машины (Ubuntu 24.04), собирают метрики CPU, RAM и DISK и отправляют их через orchestrator в backend, который сохраняет историю в PostgreSQL. BFF-слой отвечает за JWT-авторизацию и агрегацию данных для дашборда, а frontend (React + Vite) отображает круговые индикаторы и графики истории

Проект полностью контейнеризирован: все сервисы (PostgreSQL, backend, orchestrator, BFF, frontend, агент) запускаются через docker compose, что упрощает развёртывание как для разработки, так и для небольших production-инсталляций.

## Конвейер работы приложения

- Агент на каждой машине периодически собирает метрики и отправляет их в orchestrator.
- Orchestrator регистрирует агентов, поддерживает heartbeat и пересылает метрики в backend.
- Backend сохраняет метрики в PostgreSQL через SQLAlchemy-модели.
- BFF запрашивает агрегированные данные у backend, проверяет JWT-токен и отдаёт их frontend.
- Frontend визуализирует текущее состояние и историю метрик.

## Компоненты
| Компонент | Технология | Назначение |
| --------- | ---------- | ---------- |
| **agents** | Bash | Сбор CPU/RAM/DISK на Ubuntu 24.04, отправка в orchestrator |
| **orchestrator** | Python (FastAPI) | Регистрация агентов, heartbeat, приём и пересылка метрик в backend |
| **backend** | Python (FastAPI + SQLAlchemy) + PostrgreSQL 16 (alpine) | REST API, хранение истории метрик в PostgreSQL |
| **bff** | Python (FastAPI) | JWT-авторизация, агрегация данных для дашборда |
| **frontend** | React + Vite | Круговые gauges, график истории |

## Быстрый старт

### Предварительные требования

Если у вас не установлен Docker, то следует [установить](https://docs.docker.com/get-docker/) его. Также понадобится Docker Compose (v2).

Также вам понадобятся свободные порты 3000 (frontend), 8000 (backend), 8100 (orchestrator), 8200 (BFF), 5432 (PostgreSQL)

### Запуск через Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

После запуска сервисы доступны по адресам:

| Сервис       | URL                          |
| ------------ | ---------------------------- |
| Frontend     | http://localhost:3000        |
| BFF API (Swagger)    | http://localhost:8200/docs   |
| Orchestrator (Swagger) | http://localhost:8100/docs   |
| Backend API (Swagger)  | http://localhost:8000/docs   |
| PostgreSQL   | localhost:5432               |

Учётные данные по умолчанию: admin / admin. Они задаются в .env и могут быть изменены перед первым запуском.

## Установка агента

На Ubuntu 24.04:

```bash
sudo MONITORING_URL=http://<orchestrator-host>:8100 \
     AGENT_API_KEY=<agent-api-key> \
     MACHINE_NAME=web-01 \
     ./agents/install_agent.sh
```

Проверка:

```bash
systemctl status linux-monitoring-agent
journalctl -u linux-monitoring-agent -f
```

## Основные endpoint'ы

### Orchestrator

- `POST /api/v1/agents/register` — регистрация агента
- `POST /api/v1/agents/heartbeat` — heartbeat агента
- `GET  /api/v1/agents` — список агентов
- `POST /api/v1/metrics` — приём и пересылка метрик в backend

### Backend

- `POST /api/v1/metrics` — сохранить метрику
- `GET  /api/v1/machines` — список машин
- `GET  /api/v1/machines/{id}/latest` — последняя метрика
- `GET  /api/v1/machines/{id}/metrics?limit=100` — история метрик

### BFF

- `POST /api/auth/login` — получить JWT
- `GET  /api/dashboard/summary` — сводка по машинам
- `GET  /api/dashboard/history/{machine_id}?limit=100` — история для графика

Для локального запуска backend укажите `DATABASE_URL` на доступный PostgreSQL.
