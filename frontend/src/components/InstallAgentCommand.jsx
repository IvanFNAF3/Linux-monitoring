import { useMemo, useState } from "react";

// Mirrors agents/agent/agent.py exactly; keep in sync manually.
const AGENT_PY = `sudo MONITORING_URL=http://localhost:8100 \\
AGENT_API_KEY=change-me-agent-key \\
MACHINE_NAME=web-01 \\
./agents/install_agent.sh`;

export default function AddAgentBox() {
  const [copied, setCopied] = useState(false);

  const host = useMemo(() => {
    if (typeof window === "undefined") return "localhost";
    return window.location.hostname || "localhost";
  }, []);

  const command = useMemo(() => AGENT_PY, []);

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
