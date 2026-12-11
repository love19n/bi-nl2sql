# API 规范（节选）

Base URL：`/api/v1`

## 问数

### POST /query

```json
{
  "question": "上个月各区域销售额是多少？",
  "session_id": "s-123",
  "user_id": "u-1"
}
```

响应：

```json
{
  "task_id": "t-1",
  "intent": {"intent": "query", "metrics": ["销售额"], "dimensions": ["区域"]},
  "sql": "SELECT ...",
  "columns": ["region", "sales_amount"],
  "rows": [{"region": "华东", "sales_amount": 12345.0}],
  "explanation": "...",
  "attribution": null,
  "attempts": 1
}
```

### POST /tasks

创建异步任务，返回 `task_id` 与 `ws_url`。

### GET /tasks/{task_id}

查询任务状态、阶段、事件、结果。

### POST /tasks/{task_id}/cancel

取消任务。

### WS /ws/tasks/{task_id}

推送阶段事件；支持 `last_event_id` 断线补发。

## 管理

- `GET /admin/tenants`
- `GET /admin/metrics`
- `POST /admin/metrics`
- `GET /admin/models`
- `GET /admin/audit`
- `GET /admin/health`

## 评测

- `GET /eval/datasets`
- `POST /eval/runs`
- `GET /eval/runs/{run_id}`
- `GET /eval/gate`

## 错误码

| HTTP | 含义 |
|---|---|
| 400 | 参数错误 |
| 401 | 未认证 |
| 403 | 无权限 |
| 404 | 资源不存在 |
| 409 | 任务冲突 |
| 429 | 限流/配额超限 |
| 500 | 内部错误 |
| 503 | 依赖不可用/降级 |