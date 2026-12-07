import os
import asyncio
from datetime import datetime, timezone
from typing import Optional

import httpx

# Import the shared client function from local copy
from ..client import fetch_metrics_from_vm as fetch_metrics_sync


BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
DEFAULT_AGENT_HOST = os.getenv("AGENT_HOST", "host.docker.internal")


class MachineInfo:
    def __init__(self, id: int, name: str, ip: str, port: int):
        self.id = id
        self.name = name
        self.ip = ip
        self.port = port


class AgentManager:
    def __init__(self):
        self.machines_list: list[MachineInfo] = []
        self.check_timer = 30
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=10.0)
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    def register_new_machine(self, name: str, ip: str, port: int):
        current_id = len(self.machines_list)
        machine = MachineInfo(current_id, name, ip, port)
        self.machines_list.append(machine)

    def unregister_machine(self, machine_id: int):
        self.machines_list = [m for m in self.machines_list if m.id != machine_id]

    async def fetch_metrics_from_vm(self, info: MachineInfo) -> Optional[dict]:
        """Use the shared client function (run in thread pool to avoid blocking)."""
        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(
                None, fetch_metrics_sync, info.ip, info.port, 5
            )
            return result
        except Exception as e:
            print(f"Ошибка при запросе к агенту {info.name} ({info.ip}:{info.port}): {e}")
            return None

    async def save_metrics_to_backend(self, machine: MachineInfo, metrics: dict):
        client = await self._get_client()
        try:
            cpu = metrics.get("cpu_percent", 0)
            memory = metrics.get("memory", {})
            disk = metrics.get("disk", {})

            ram_percent = memory.get("percent", 0) if isinstance(memory, dict) else 0
            disk_percent = disk.get("percent", 0) if isinstance(disk, dict) else 0

            payload = {
                "machine_name": machine.name,
                "hostname": machine.ip,
                "cpu_percent": float(cpu),
                "ram_percent": float(ram_percent),
                "disk_percent": float(disk_percent),
                "created_at": datetime.now(timezone.utc).isoformat()
            }

            response = await client.post(
                f"{BACKEND_URL}/api/v1/metrics",
                json=payload
            )
            response.raise_for_status()
            print(f"Метрики сохранены для {machine.name}: CPU={cpu}%, RAM={ram_percent}%, DISK={disk_percent}%")
        except httpx.RequestError as e:
            print(f"Ошибка при сохранении метрик в бэкенд для {machine.name}: {e}")
        except httpx.HTTPStatusError as e:
            print(f"HTTP ошибка от бэкенда для {machine.name}: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            print(f"Неожиданная ошибка при обработке метрик для {machine.name}: {e}")

    async def collect_once(self):
        for machine in self.machines_list:
            metrics = await self.fetch_metrics_from_vm(machine)
            if metrics:
                await self.save_metrics_to_backend(machine, metrics)


manager = AgentManager()


async def run_orchestrator_loop():
    print("Orchestrator loop started", flush=True)
    while True:
        try:
            start = asyncio.get_event_loop().time()
            print(f"Collecting metrics from {len(manager.machines_list)} machines...", flush=True)
            await manager.collect_once()
            elapsed = asyncio.get_event_loop().time() - start
            sleep_time = max(0, manager.check_timer - elapsed)
            print(f"Collection done, sleeping {sleep_time:.1f}s", flush=True)
            await asyncio.sleep(sleep_time)
        except Exception as e:
            print(f"Error in orchestrator loop: {e}", flush=True)
            await asyncio.sleep(5)