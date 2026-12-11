import { useEffect, useState } from "react";
import { fetchDashboard } from "../api";
import type { DashboardData } from "../api";

const CARDS = [
  { key: "queriesToday", label: "今日问数", suffix: "" },
  { key: "successRate", label: "任务成功率", suffix: "%" },
  { key: "p95Latency", label: "P95 延迟", suffix: "ms" },
  { key: "activeTenants", label: "活跃租户", suffix: "" },
  { key: "queueDepth", label: "队列积压", suffix: "" },
] as const;

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);

  useEffect(() => {
    void fetchDashboard().then(setData);
  }, []);

  return (
    <div className="page">
      <section className="stat-grid">
        {CARDS.map((card) => {
          const raw = data ? data[card.key] : 0;
          const value = card.key === "successRate" ? (raw * 100).toFixed(1) : raw.toLocaleString();
          return (
            <div className="stat-card" key={card.key}>
              <span>{card.label}</span>
              <strong>{value}<small>{card.suffix}</small></strong>
            </div>
          );
        })}
      </section>
      <section className="panel">
        <div className="panel-head">
          <h2>最近任务</h2>
          <span>实时</span>
        </div>
        <table>
          <thead>
            <tr><th>任务</th><th>租户</th><th>问题</th><th>阶段</th><th>耗时</th></tr>
          </thead>
          <tbody>
            {[
              ["t-9f2a", "t-sales", "上个月各区域销售额", "completed", "4.2s"],
              ["t-8c1b", "t-finance", "Q3 费用环比为什么上升", "attributing", "12.8s"],
              ["t-7d4e", "t-sales", "线上渠道 Top10 商品", "executing", "2.1s"],
              ["t-6a9f", "t-inventory", "库存周转天数趋势", "retrieving", "0.9s"],
            ].map((row) => (
              <tr key={row[0]}>
                {row.map((cell) => <td key={cell}>{cell}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}