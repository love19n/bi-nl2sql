const METRICS = [
  ["销售额", "SUM(pay_amount)", "v3", "active"],
  ["订单量", "COUNT(DISTINCT order_id)", "v2", "active"],
  ["客单价", "SUM(pay_amount)/COUNT(DISTINCT order_id)", "v1", "active"],
  ["库存周转天数", "AVG(inventory_days)", "v2", "draft"],
];

export default function SchemaCatalog() {
  return (
    <div className="page">
      <section className="panel">
        <div className="panel-head">
          <h2>指标语义层</h2>
          <span>800+ metrics · 3,000+ tables</span>
        </div>
        <table>
          <thead>
            <tr><th>指标</th><th>表达式</th><th>版本</th><th>状态</th></tr>
          </thead>
          <tbody>
            {METRICS.map((row) => (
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