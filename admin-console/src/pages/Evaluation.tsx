const RUNS = [
  ["nl2sql_200", "v3", "87%", "81%", "passed"],
  ["nl2sql_200", "v2", "84%", "79%", "passed"],
  ["attribution_50", "v2", "—", "92%", "passed"],
];

export default function Evaluation() {
  return (
    <div className="page">
      <section className="panel">
        <div className="panel-head"><h2>评测与回归门禁</h2><span>Schema Recall ≥ 85% · SQL ≥ 78%</span></div>
        <table>
          <thead><tr><th>数据集</th><th>版本</th><th>Schema Recall</th><th>SQL 准确率</th><th>门禁</th></tr></thead>
          <tbody>
            {RUNS.map((row) => (
              <tr key={row.join("-")}>{row.map((cell) => <td key={cell}>{cell}</td>)}</tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}