# 数据模型

## 1. 核心实体

```mermaid
erDiagram
    TENANT ||--o{ USER : has
    TENANT ||--o{ DATASOURCE : owns
    DATASOURCE ||--o{ SCHEMA_TABLE : contains
    SCHEMA_TABLE ||--o{ SCHEMA_COLUMN : contains
    TENANT ||--o{ METRIC : defines
    METRIC ||--o{ METRIC_VERSION : versions
    TENANT ||--o{ QUERY_TASK : runs
    QUERY_TASK ||--o{ TASK_EVENT : emits
    QUERY_TASK ||--o{ SQL_ATTEMPT : tries
    TENANT ||--o{ EXPERIENCE : learns
    TENANT ||--o{ EVAL_DATASET : owns
    EVAL_DATASET ||--o{ EVAL_CASE : contains
    EVAL_RUN ||--o{ EVAL_RESULT : produces
```

## 2. 关键表

### tenant

| 字段 | 类型 | 说明 |
|---|---|---|
| tenant_id | varchar(64) PK | 租户 ID |
| name | varchar(128) | 租户名称 |
| isolation_level | varchar(32) | logical / dedicated |
| quota_json | json | 并发、日查询、扫描量、Token |
| status | varchar(16) | active / suspended |

### metric

| 字段 | 类型 | 说明 |
|---|---|---|
| metric_id | varchar(64) PK | 指标 ID |
| tenant_id | varchar(64) | 租户 |
| name | varchar(128) | 指标名 |
| expression | text | 聚合表达式 |
| synonyms | json | 同义词 |
| dimensions | json | 可用维度 |
| version | int | 版本 |
| status | varchar(16) | draft / active / deprecated |

### query_task

| 字段 | 类型 | 说明 |
|---|---|---|
| task_id | varchar(64) PK | 任务 ID |
| tenant_id | varchar(64) | 租户 |
| user_id | varchar(64) | 用户 |
| question | text | 原始问题 |
| intent_json | json | 意图/槽位 |
| status | varchar(16) | queued/running/completed/failed/cancelled |
| stage | varchar(32) | 阶段 |
| sql_final | text | 最终 SQL |
| result_summary | json | 结果摘要 |
| error_code | varchar(64) | 错误码 |
| created_at / updated_at | datetime | 时间 |

### task_event

| 字段 | 类型 | 说明 |
|---|---|---|
| event_id | bigint PK | 自增 |
| task_id | varchar(64) | 任务 |
| stage | varchar(32) | 阶段 |
| status | varchar(16) | running/completed/failed |
| payload_json | json | 事件负载 |
| created_at | datetime | 时间 |

### sql_attempt

| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint PK | 自增 |
| task_id | varchar(64) | 任务 |
| attempt | int | 第几次 |
| sql_text | text | SQL |
| validation | json | 校验结果 |
| error_type | varchar(64) | 错误分类 |
| execution_ms | int | 执行耗时 |
| scanned_rows | bigint | 扫描行数 |

### experience

| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint PK | 自增 |
| tenant_id | varchar(64) | 租户 |
| normalized_query | text | 标准化问题 |
| query_vector | blob | 向量 |
| sql_text | text | 成功 SQL |
| schema_version | varchar(32) | Schema 版本 |
| success_count | int | 成功次数 |
| feedback_score | decimal | 反馈分 |
| status | varchar(16) | active/expired |

## 3. 索引与分区

- `query_task`：`(tenant_id, created_at)`、`(status, updated_at)`、`task_id` 主键。
- `task_event`：`(task_id, event_id)`。
- `sql_attempt`：`(task_id, attempt)`。
- `experience`：`(tenant_id, schema_version)` + 向量索引。
- ClickHouse 事实表按日期分区，按常用维度排序。

## 4. 数据生命周期

- 任务/事件：热数据 30 天，冷数据归档对象存储。
- 审计：保留 1 年，满足合规。
- 经验库：按 Schema 版本失效，长期未用衰减。
- 评测集：版本化，随业务变更扩充。