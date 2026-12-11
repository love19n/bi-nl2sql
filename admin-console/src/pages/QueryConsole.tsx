import { useState } from "react";

export default function QueryConsole() {
  const [question, setQuestion] = useState("上个月各区域销售额是多少？");
  const [result, setResult] = useState<string>("");

  function run() {
    setResult(
      JSON.stringify(
        {
          sql: "SELECT r.region_name, SUM(o.pay_amount) FROM dwd_sales_order o JOIN dim_region r ...",
          rows: 3,
          attempts: 1,
          latency_ms: 2140,
        },
        null,
        2,
      ),
    );
  }

  return (
    <div className="page">
      <section className="panel">
        <div className="panel-head"><h2>问数控制台</h2><span>Demo result</span></div>
        <div className="query-box">
          <textarea value={question} onChange={(event) => setQuestion(event.target.value)} />
          <button onClick={run}>运行</button>
        </div>
        {result && <pre className="result">{result}</pre>}
      </section>
    </div>
  );
}