import requests
import time

class MachineInfo:
    id: int
    ip: str
    port: int

    def __init__(self, id, ip, port):
        self.id = id
        self.ip = ip
        self.port = port
        pass

class AgentManager:
    machines_list: list[MachineInfo] = None
    metrics_dict = {}
    check_timer = 30

    def register_new_machine(self, id: str, port: int):
        current_id = len(self.machines_list)
        machine = MachineInfo(current_id, id, port)
        self.machines_list.append(machine)

    def unregister_machine(id: int):
        pass

    def start_main_loop(self):
        while True:
            start = time.monotonic()
    
            for machine in self.machines_list:
                metrics = self.fetch_metrics_from_vm(machine)
                if metrics:
                    self.metrics_dict[machine.id] = metrics
                    #У нас есть коллекция обновленная, записать в БД
      
            elapsed = time.monotonic() - start
            time.sleep(max(0, self.check_timer - elapsed))

    def fetch_metrics_from_vm(info: MachineInfo):
        try:
            response = requests.get(f"http://{info.id}:{info.ip}/metrics", timeout=5)
            response.raise_for_status() # Проверка на ошибки HTTP
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при запросе к агенту: {e}")
            return None
   

# one_machine = MachineInfo(1, "192.168.122.10", 8000)