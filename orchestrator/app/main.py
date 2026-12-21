from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.src.main import manager, run_orchestrator_loop


@asynccontextmanager
async def lifespan(_: FastAPI):
    agent_host = os.getenv("AGENT_HOST", "host.docker.internal")
    agent_port = int(os.getenv("AGENT_PORT", "8889"))
    print(f"Registering machine: vm-agent-1 at {agent_host}:{agent_port}", flush=True)
    manager.register_new_machine("vm-agent-1", agent_host, agent_port)
    print(f"Machines registered: {len(manager.machines_list)}", flush=True)
    
    import asyncio
    task = asyncio.create_task(run_orchestrator_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    await manager.close()


app = FastAPI(
    title="Linux Monitoring Orchestrator",
    version="0.1.0", 
    lifespan=lifespan,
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


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "orchestrator"}


@app.get("/machines", tags=["machines"])
def list_machines() -> list[dict]:
    return [
        {"id": m.id, "name": m.name, "ip": m.ip, "port": m.port}
        for m in manager.machines_list
    ]


@app.post("/machines", tags=["machines"])
def register_machine(name: str, ip: str, port: int) -> dict:
    manager.register_new_machine(name, ip, port)
    return {"status": "registered", "name": name, "ip": ip, "port": port}