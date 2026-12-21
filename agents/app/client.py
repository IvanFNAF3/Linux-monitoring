import requests
from typing import Optional, Dict, Any


def fetch_metrics_from_vm(ip: str = "127.0.0.1", port: int = 8888, timeout: int = 5) -> Optional[Dict[str, Any]]:
    """Fetch metrics from agent running on VM.
    
    Args:
        ip: IP address of the VM/agent
        port: Port the agent is listening on
        timeout: Request timeout in seconds
    
    Returns:
        Dict with metrics or None on error
    """
    try:
        response = requests.get(f"http://{ip}:{port}/metrics", timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Ошибка при запросе к агенту {ip}:{port}: {e}")
        return None
