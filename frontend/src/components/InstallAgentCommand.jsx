import { useMemo, useState } from "react";

// Mirrors agents/agent/agent.py exactly; keep in sync manually.
const AGENT_PY = `# agent_app.py (внутри виртуальной машины)
from fastapi import FastAPI
import uvicorn
import psutil # Предполагается, что ваша функция использует psutil

# Ваша существующая функция (пример)
def get_system_metrics():
    # ... ваша логика сбора метрик ...
    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory": psutil.virtual_memory()._asdict(),
        "disk": psutil.disk_usage('/')._asdict()
    }

app = FastAPI()

@app.get("/metrics")
def metrics_endpoint():
    """Эндпоинт, вызывающий вашу функцию."""
    return get_system_metrics()

if __name__ == "__main__":
    # host="0.0.0.0" делает сервер доступным извне
    uvicorn.run(app, host="0.0.0.0", port=8889)
`;

const AGENT_PORT = 8889;
const ORCH_PORT = 8100;

export default function InstallAgentCommand() {
  const [copied, setCopied] = useState(false);
  const host = typeof window !== "undefined" ? window.location.hostname || "localhost" : "localhost";

  const command = useMemo(() => {
    return `sudo bash <<'EOS'
set -e
apt-get update
apt-get install -y python3 python3-venv curl
mkdir -p /opt/linux-monitoring-agent
cat > /opt/linux-monitoring-agent/agent.py <<'PYEOF'
${AGENT_PY}
PYEOF
python3 -m venv /opt/linux-monitoring-agent/venv
/opt/linux-monitoring-agent/venv/bin/pip install --upgrade pip
/opt/linux-monitoring-agent/venv/bin/pip install fastapi uvicorn psutil
cat > /etc/systemd/system/linux-monitoring-agent.service <<'UNIT'
[Unit]
Description=Linux Monitoring Agent
After=network.target

[Service]
ExecStart=/opt/linux-monitoring-agent/venv/bin/python /opt/linux-monitoring-agent/agent.py
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now linux-monitoring-agent
AGENT_IP=$(hostname -I | awk '{print $1}')
curl -fsS -X POST "http://${host}:${ORCH_PORT}/machines?name=$(hostname)&ip=$AGENT_IP&port=${AGENT_PORT}"
EOS`;
  }, [host]);

  const handleCopy = async () => {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(command);
      } else {
        const ta = document.createElement("textarea");
        ta.value = command;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
      }
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (e) {
      setCopied(false);
    }
  };

  return (
    <section style={boxStyle}>
      <h2 style={{ margin: 0, fontSize: 20, color: "#e2e8f0" }}>Добавить сервер / агент</h2>
      <p style={{ color: "#94a3b8", fontSize: 13, marginTop: 8 }}>
        Выполните на целевом Linux-сервере:
      </p>
      <pre style={preStyle}>
        <code>{command}</code>
      </pre>
      <button type="button" onClick={handleCopy} style={btnStyle}>
        {copied ? "Скопировано" : "Копировать"}
      </button>
      <p style={{ color: "#64748b", fontSize: 12, marginTop: 10 }}>
        Хост берётся из адреса страницы ({host}). Если дашборд открыт не с того сервера,
        замените хост на IP сервера мониторинга. Используется первый найденный IP интерфейса —
        при нескольких интерфейсах отредактируйте команду.
      </p>
    </section>
  );
}

const boxStyle = {
  padding: 22,
  borderRadius: 20,
  border: "1px solid #1e293b",
  background: "rgba(15, 23, 42, 0.72)",
  marginBottom: 24,
};

const preStyle = {
  marginTop: 12,
  padding: 14,
  borderRadius: 12,
  border: "1px solid #1e293b",
  background: "rgba(15, 23, 42, 0.72)",
  color: "#e2e8f0",
  fontSize: 12,
  maxHeight: 320,
  overflow: "auto",
  whiteSpace: "pre",
};

const btnStyle = {
  marginTop: 10,
  padding: "8px 14px",
  borderRadius: 10,
  border: "1px solid #38bdf8",
  background: "transparent",
  color: "#38bdf8",
};
