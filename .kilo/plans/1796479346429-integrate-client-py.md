# Plan: Integrate agents/app/client.py into Orchestrator

## Problem
- Orchestrator's `/machines` returns empty — lifespan not registering machine
- Orchestrator duplicates `fetch_metrics_from_vm` logic instead of using `agents/app/client.py`
- Need to reuse existing client module and fix machine registration

## Current State
- `agents/app/client.py` exists with `fetch_metrics_from_vm()` (hardcoded 127.0.0.1:8888)
- `orchestrator/app/src/main.py` has duplicate `fetch_metrics_from_vm` method
- Orchestrator FastAPI app (`orchestrator/app/main.py`) has lifespan that should register machine but doesn't work

## Tasks

### 1. Make client.py reusable
- Remove hardcoded constants, make `fetch_metrics_from_vm(ip, port)` accept parameters
- Remove the `print(fetch_metrics_from_vm())` call at module level

### 2. Fix orchestrator lifespan machine registration
- Ensure lifespan runs and registers machine from env vars (AGENT_HOST, AGENT_PORT)
- Add error handling/logging to see why it's silent

### 3. Use client.py in orchestrator
- Import `fetch_metrics_from_vm` from `agents.app.client`
- Call it from `AgentManager.collect_once()` / `save_metrics_to_backend()`

### 4. Verify end-to-end
- `GET /machines` returns registered machine
- Orchestrator logs show "Метрики сохранены для..." every 30s
- Backend receives POST `/api/v1/metrics`
- DB has metrics rows
- BFF `/api/dashboard/summary` shows data

## Files to Modify
1. `agents/app/client.py` — make function parametric, remove module-level call
2. `orchestrator/app/src/main.py` — import and use client function
3. `orchestrator/app/main.py` — fix lifespan registration, add startup logging

## Validation Commands
```bash
curl http://localhost:8100/machines
docker-compose logs orchestrator | grep -E "(Registering|Machines registered|Метрики сохранены)"
docker-compose exec postgres psql -U monitoring -d monitoring -c "SELECT * FROM metrics ORDER BY created_at DESC LIMIT 3;"
curl http://localhost:8200/api/dashboard/summary
```