import { useEffect, useState } from "react";
import Dashboard from "./pages/Dashboard";
import QueryConsole from "./pages/QueryConsole";
import SchemaCatalog from "./pages/SchemaCatalog";
import Evaluation from "./pages/Evaluation";

const NAV = [
  { key: "dashboard", label: "运营总览" },
  { key: "schema", label: "语义与 Schema" },
  { key: "query", label: "问数控制台" },
  { key: "evaluation", label: "评测与门禁" },
];

export default function App() {
  const [tab, setTab] = useState("dashboard");
  const [clock, setClock] = useState(new Date().toLocaleTimeString());

  useEffect(() => {
    const timer = setInterval(() => setClock(new Date().toLocaleTimeString()), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="logo">
          <span className="logo-mark">DM</span>
          <div>
            <strong>DataMind BI</strong>
            <small>Enterprise NL2SQL</small>
          </div>
        </div>
        <nav>
          {NAV.map((item) => (
            <button key={item.key} className={tab === item.key ? "active" : ""} onClick={() => setTab(item.key)}>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="status-dot" /> 生产环境 · {clock}
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div>
            <h1>{NAV.find((item) => item.key === tab)?.label}</h1>
            <p>多租户 · 语义层 · 受控编排 · 评测门禁</p>
          </div>
          <div className="topbar-actions">
            <span className="pill">Demo data</span>
            <span className="pill">租户：t-sales</span>
            <span className="pill">角色：admin</span>
          </div>
        </header>
        {tab === "dashboard" && <Dashboard />}
        {tab === "schema" && <SchemaCatalog />}
        {tab === "query" && <QueryConsole />}
        {tab === "evaluation" && <Evaluation />}
      </main>
    </div>
  );
}