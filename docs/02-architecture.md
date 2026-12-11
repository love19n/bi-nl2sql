# DataMind BI 架构设计

## 1. 设计目标

| 目标 | 设计手段 |
|---|---|
| 准确性 | 语义层 + 混合检索 + SQL 校验 + 自纠错 + 评测门禁 |
| 安全 | 租户隔离 + RBAC + AST 白名单 + 只读沙箱 + 配额 + 审计 |
| 可扩展 | 控制面/数据面/执行面分离；能力层可插拔 |
| 可观测 | Trace / Metrics / Log / 任务事件 / 慢查询 |
| 成本可控 | 模型分级、Token 预算、结果缓存、经验库复用 |
| 高可用 | 多副本、MQ 削峰、降级、熔断、HPA、容灾 |

## 2. 总体拓扑

```mermaid
flowchart LR
    subgraph Edge["边缘层"]
        CDN["CDN / WAF"]
        NG["Nginx Ingress"]
    end
    subgraph App["应用层"]
        API["FastAPI API"]
        WS["WebSocket Gateway"]
        ADMIN["Admin Console"]
    end
    subgraph Control["控制面"]
        IAM["IAM / SSO"]
        TENANT["Tenant Service"]
        SEM["Semantic Registry"]
        EVAL["Eval Service"]
        MODEL["Model Gateway"]
    end
    subgraph Data["数据面"]
        ORCH["Workflow Orchestrator"]
        RET["Hybrid Retriever"]
        SQLG["SQL Generator"]
        SQLV["SQL Validator / Corrector"]
        ATTR["Attribution Engine"]
    end
    subgraph Exec["执行面"]
        SCHED["Scheduler"]
        MQ["MQ"]
        WK["Workers"]
        SB["Sandbox"]
        QUOTA["Quota Manager"]
    end
    subgraph Store["存储"]
        MYSQL[("MySQL")]
        CH[("ClickHouse")]
        REDIS[("Redis")]
        VEC[("Vector DB")]
        OBJ[("Object Storage")]
    end
    CDN --> NG --> API
    NG --> WS
    API --> IAM
    API --> TENANT
    API --> ORCH
    ORCH --> RET
    ORCH --> SQLG
    SQLG --> SQLV
    ORCH --> ATTR
    ORCH --> SCHED
    SCHED --> MQ --> WK --> SB
    WK --> QUOTA
    SB --> CH
    RET --> VEC
    ORCH --> REDIS
    API --> MYSQL
    EVAL --> MYSQL
    ADMIN --> API
```

## 3. 问数主链路

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant API as 接入层
    participant IAM as 租户/权限
    participant O as 编排层
    participant S as 语义层
    participant R as 混合检索
    participant G as SQL 生成
    participant V as 校验/纠错
    participant Q as 配额/调度
    participant E as 沙箱
    participant CH as ClickHouse

    U->>API: 自然语言问题
    API->>IAM: 鉴权 + 租户上下文
    IAM-->>API: tenant/user/roles
    API->>O: 创建问数任务
    O->>S: 指标/维度/口径解析
    S-->>O: 指标定义 + 候选表
    O->>R: 向量 + BM25 + 词典召回
    R-->>O: 表/列/Join 关系
    O->>G: 结构化 Prompt 生成 SQL
    G->>V: SQLGlot 校验
    alt 校验失败
        V-->>G: 错误分类 + 修复提示
        G->>G: 有界重试
    end
    O->>Q: 租户配额 + 队列优先级
    Q->>E: 提交执行
    E->>CH: 只读查询
    CH-->>E: 结果
    E-->>O: 结果 + 扫描量
    O-->>API: 结果 / 图表 / 归因
    API-->>U: 分阶段进度 + 结果
```

## 4. 多租户模型

- **隔离级别**：逻辑隔离（tenant_id）为主，重点租户可独立 ClickHouse 集群。
- **元数据**：`tenant_id` 贯穿 Schema、指标、任务、经验库、审计。
- **权限**：租户 → 角色 → 资源（库/表/列/指标）→ 操作（query/export/admin）。
- **配额**：并发任务数、每日查询数、扫描行数、结果行数、Token 预算。
- **审计**：所有 SQL、模型调用、导出、权限变更写入审计流。

## 5. 语义层

语义层是 NL2SQL 准确率的地基：

| 组件 | 作用 |
|---|---|
| Metric Registry | 指标名称、表达式、口径、同义词、版本 |
| Dimension Registry | 维度层级、枚举、时间粒度 |
| Glossary | 业务术语、别名、所属域 |
| Lineage | 指标 → 表/列、指标 → 指标的血缘 |
| Guardrail | 指标变更审批、影响分析、版本回滚 |

## 6. 检索层

- 三路召回：向量（BGE）、BM25、词典/规则。
- RRF 融合，按表聚合，TopK。
- 列级剪枝：Query 相关列、指标依赖列、Join/过滤列必留。
- Join 图：外键 + 业务关系，BFS 补桥接表，限制深度/表数。
- 排序特征：语义相似度、关键词命中、指标命中、历史成功率、租户偏好。

## 7. SQL 管线

```text
意图/槽位
  → 语义层指标解析
  → Schema 检索
  → Prompt 生成
  → SQLGlot 静态校验
  → 错误分类
  → 有界重试 / 修复
  → 优化器（分区裁剪、Limit 下推）
  → 配额检查
  → 沙箱执行
  → 结果格式化 / 归因
```

错误分类：语法、未知表、未知列、列歧义、缺 Join、聚合错误、方言、安全违规、执行错误。安全违规不重试，直接拒绝并审计。

## 8. 异步与事件

- 任务状态机：`CREATED → PARSING → ROUTING → RETRIEVING → GENERATING → VALIDATING → EXECUTING → FORMATTING → COMPLETED`。
- MQ Topic：`query.task`、`attribution.task`、`eval.task`、`audit.event`。
- Worker：按队列独立扩容，心跳 + 幂等 + 可取消。
- 事件流：Redis Stream / MySQL 事件表；WebSocket 按 `event_id` 断线补发。
- 调度：租户公平队列、优先级、超时、重试、死信。

## 9. 执行沙箱

| 层 | 措施 |
|---|---|
| 网络 | 分析库独立 VPC / 子网，仅沙箱可访问 |
| 身份 | 只读账号，按租户/表/列授权 |
| SQL | AST 白名单，只允许 SELECT，函数白名单 |
| 资源 | max_execution_time、max_memory_usage、max_result_rows、扫描量上限 |
| 结果 | 敏感列脱敏、导出审批 |
| 审计 | 用户、租户、SQL、扫描量、耗时、错误 |

## 10. 可观测性与 SLO

| 指标 | 目标 |
|---|---|
| 端到端 P95 | < 8s |
| 简单查询 P95 | < 3s |
| 任务成功率 | > 99% |
| SQL 执行错误率 | < 1% |
| 可用性 | 99.95% |
| 队列积压 | < 5 分钟 |

指标：QPS、任务数、阶段耗时、Schema 召回率、SQL 重试次数、Token 用量、沙箱扫描量、租户配额使用率。

## 11. 降级与容错

- 模型不可用：切换备用模型 / 规则模板 / 返回相似 Query。
- ClickHouse 过载：限流、排队、降级归因、只返回缓存结果。
- 检索失败：回退到词典/全量 Schema。
- WebSocket 断开：事件补发 + 结果轮询。
- 评测失败：拦截发布、回滚 Prompt/模型版本。

## 12. 部署拓扑

- `api`：3–20 副本，HPA 按 CPU/QPS。
- `ws-gateway`：3+ 副本，Redis Pub/Sub。
- `query-worker`：按队列长度扩容。
- `attribution-worker`：独立队列，避免阻塞问数。
- `eval-worker`：低优先级，离线运行。
- `mysql`：主从 + 备份。
- `clickhouse`：副本 + 分片。
- `redis`：哨兵/集群。
- `mq`：集群 + 死信队列。