# DataMind BI · 企业级智能问数与归因分析平台

<p align="center">
  <img src="docs/assets/banner.svg" alt="DataMind BI" width="900">
</p>

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-reference%20implementation-orange)

> 多租户 · 语义层 · 受控编排 · 混合检索 · SQL 自纠错 · 安全沙箱 · 评测门禁 · 可观测性

DataMind BI 是面向大型企业的自然语言取数与归因分析平台。业务人员用自然语言提问，平台完成意图识别、指标语义解析、Schema 检索、SQL 生成与自纠错、沙箱执行、可视化与归因分析，并通过异步任务和 WebSocket 提供可追踪的长任务体验。

> **项目说明**：本仓库是从真实项目抽象出的脱敏参考实现，重点展示**架构设计、核心链路和工程化方法**。文中的租户规模、QPS、SLO、准确率等是项目背景/设计目标，**不是本仓库的实测数据**；Demo 默认使用 SQLite、内存队列和 Mock LLM，生产适配器在 `infrastructure/`、`workers/`、`deploy/` 中给出接口和示例清单。

这个仓库同时包含：

- **可运行 Demo 切片**：FastAPI + SQLite + Mock LLM，单机即可跑通问数、归因、异步任务与 WebSocket。
- **生产级架构骨架**：多租户、语义层、调度器、执行沙箱、评测门禁、K8s/Helm、Prometheus 等模块与部署清单。

## 1. 平台定位

传统 BI 解决“固定报表”，DataMind BI 解决“临时、长尾、探索式”的取数与分析需求：

- 业务方不写 SQL，直接问“上个月华东销售额为什么下降？”
- 平台自动完成指标口径匹配、表路由、Schema 检索、SQL 生成、校验、执行和归因。
- 复杂问题转人工，高频问题沉淀为经验库，指标口径沉淀为语义层。
- 全链路可观测、可评测、可审计、可灰度。

## 2. 项目背景与设计目标

| 维度 | 设计目标 |
|---|---|
| 业务域 | 5+（销售、库存、财务、供应链、经营分析） |
| Schema 规模 | 3,000+ 表、20,000+ 列 |
| 指标数量 | 800+，全部纳入语义层 |
| 租户 | 20+ 业务租户，逻辑隔离 |
| 日均问数 | 20,000+ |
| 峰值 QPS | 300 |
| P95 端到端延迟 | < 8s；简单查询 < 3s |
| 可用性 | 99.95% |
| 评测集 | 200+ gold cases，持续扩充 |
| Schema Recall@10 | 87% |
| SQL 首次执行准确率 | 81% |

> 以上是项目背景中的设计目标，不是本仓库的实测数据。本仓库只提供脱敏参考实现和合成 Demo 数据，重点在架构与核心链路。

## 3. 总体架构

```mermaid
flowchart TB
    subgraph Access["接入层"]
        NG["Nginx / Ingress"]
        API["FastAPI 多副本"]
        WS["WebSocket 网关"]
        SSO["SSO / OAuth2 / LDAP"]
    end

    subgraph Control["控制面"]
        TENANT["租户与权限"]
        SEMANTIC["语义层 / 指标注册"]
        MODEL["模型路由"]
        EVAL["评测与门禁"]
        CONFIG["配置中心"]
    end

    subgraph Data["数据面"]
        ORCH["受控工作流编排"]
        ROUTE["意图分析与表路由"]
        RETR["Schema 混合检索"]
        SQL["SQL 生成 / 校验 / 纠错 / 优化"]
        MEM["会话记忆 + 经验库"]
        ATTR["归因 Skill"]
    end

    subgraph Exec["执行面"]
        SCHED["任务调度器"]
        MQ["消息队列"]
        WORKER["Query / Attribution / Eval Worker"]
        SANDBOX["ClickHouse 安全沙箱"]
        QUOTA["租户配额 / 资源限制"]
    end

    subgraph Storage["存储层"]
        MYSQL[("MySQL<br/>元数据/租户/任务")]
        CH[("ClickHouse<br/>分析数据")]
        REDIS[("Redis<br/>缓存/状态/锁")]
        VEC[("向量索引<br/>FAISS/Milvus")]
    end

    NG --> API
    API --> SSO
    API --> ORCH
    WS --> REDIS
    ORCH --> ROUTE --> RETR --> SQL
    ORCH --> MEM
    ORCH --> ATTR
    SQL --> SCHED --> MQ --> WORKER --> SANDBOX
    SANDBOX --> CH
    QUOTA --> SANDBOX
    Control --> Data
    Data --> Storage
```

### 三层划分

| 层 | 职责 | 关键模块 |
|---|---|---|
| 控制面 | 租户、权限、语义、模型、评测、配置 | `security/`、`semantic/`、`evaluation/`、`infrastructure/llm_gateway.py` |
| 数据面 | 问数主链路、检索、生成、纠错、归因、记忆 | `orchestration/`、`retrieval/`、`sql/`、`attribution/` |
| 执行面 | 任务调度、异步 Worker、沙箱、配额、审计 | `workers/`、`execution/`、`deploy/k8s/` |

## 4. 核心能力矩阵

| 能力 | 说明 | 代码落点 |
|---|---|---|
| 多租户隔离 | 租户级 Schema、权限、配额、审计 | `security/tenant.py` |
| 语义层 | 指标、维度、口径、同义词、血缘 | `semantic/metrics.py`、`semantic/lineage.py` |
| 混合检索 | 向量 + BM25 + 词典 + RRF + 列剪枝 + Join 扩展 | `retrieval/` |
| SQL 自纠错 | SQLGlot 校验、错误分类、有界重试、降级 | `sql/corrector.py` |
| SQL 优化 | 分区裁剪、Limit 下推、投影裁剪、Join 提示 | `sql/optimizer.py` |
| 安全沙箱 | 只读、白名单、资源限制、结果脱敏 | `execution/sandbox.py`、`execution/quotas.py` |
| 异步任务 | MQ + Worker + 状态机 + WebSocket 进度 | `workers/`、`core/state_machine.py` |
| 双层记忆 | 短期会话 + 长期 Query-SQL 经验库 | `memory/` |
| 归因分析 | 维度下钻、贡献度、确定性计算、模型只写解释 | `attribution/` |
| 评测门禁 | 离线评测、回归门禁、灰度、Badcase 回流 | `evaluation/` |
| 可观测性 | Metrics / Trace / Log / SLO / 审计 | `infrastructure/observability.py` |
| 交付 | Docker、K8s、Helm、HPA、Nginx、Prometheus | `deploy/` |

## 5. 技术栈

- **接入**：FastAPI、Uvicorn、Nginx、WebSocket、SSE
- **编排**：自研受控工作流 + 状态机；局部可插拔 Agent
- **检索**：BM25、BGE Embedding、FAISS / Milvus、RRF、Cross-Encoder Reranker
- **SQL**：SQLGlot、ClickHouse Dialect、自研 error taxonomy
- **存储**：MySQL、ClickHouse、Redis、MinIO
- **异步**：RabbitMQ / Kafka、Worker 池、任务表、事件流
- **模型**：私有化 vLLM / OpenAI-compatible API / 统一模型网关
- **交付**：Docker、K8s、Helm、HPA、Prometheus、Grafana、OpenTelemetry
- **前端**：React + TypeScript + Vite（管理控制台）

## 6. 目录结构

```text
bi-nl2sql/
├── src/bi_nl2sql/
│   ├── main.py                  # API 装配入口
│   ├── models.py                # 共享领域模型
│   ├── catalog.py               # Demo Schema / 指标
│   ├── retrieval.py             # Demo 混合检索
│   ├── sql_pipeline.py          # Demo SQL 生成 / 校验 / 沙箱
│   ├── attribution.py           # Demo 归因
│   ├── workflow.py              # Demo 任务编排
│   ├── api/                     # 生产 API 路由、鉴权依赖
│   ├── core/                    # 状态机、事件、错误
│   ├── orchestration/           # 调度、补偿、任务编排
│   ├── semantic/                # 指标、血缘、术语
│   ├── retrieval/               # 向量、融合、Join 图
│   ├── sql/                     # 优化、纠错、方言
│   ├── execution/               # 配额、审计
│   ├── security/                # RBAC、租户、Prompt 防护
│   ├── evaluation/              # 数据集、Runner、门禁
│   ├── infrastructure/          # MySQL/ClickHouse/Redis/LLM 网关
│   └── workers/                 # Query / Attribution / Eval Worker
├── admin-console/               # React 管理控制台
├── deploy/                      # K8s / Helm / Nginx / Prometheus
├── eval/                        # 评测数据集与报告
├── scripts/                     # 评测、压测、种子数据
├── tests/                       # 单元 / 集成测试
└── docs/                        # 架构、数据模型、安全、评测、部署、API
```

## 7. 快速开始（Demo）

```bash
cd bi-nl2sql
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
uvicorn bi_nl2sql.main:app --reload --port 8000
```

```bash
curl -X POST http://127.0.0.1:8000/api/v1/query ^
  -H "Content-Type: application/json" ^
  -d "{\"question\":\"上个月各区域销售额是多少？\",\"session_id\":\"demo-1\"}"
```

归因：

```bash
curl -X POST http://127.0.0.1:8000/api/v1/query ^
  -H "Content-Type: application/json" ^
  -d "{\"question\":\"上个月销售额为什么下降？按区域归因\"}"
```

管理控制台：

```bash
cd admin-console
npm install
npm run dev
```

## 8. 生产部署

```bash
helm upgrade --install datamind-bi deploy/helm \
  --namespace datamind \
  --create-namespace \
  -f deploy/helm/values.yaml
```

核心组件：

- `api`：FastAPI 多副本，HPA 3–20
- `worker`：Query / Attribution / Eval 三类 Worker，按队列扩容
- `ws-gateway`：WebSocket 网关，Redis Pub/Sub 广播
- `redis`：缓存、会话、任务进度、分布式锁
- `mysql`：元数据、租户、任务、经验库
- `clickhouse`：分析数据，只读沙箱
- `ingress`：统一入口、TLS、限流
- `prometheus`：指标采集与告警

## 9. 文档索引

- [架构设计](docs/02-architecture.md)
- [数据模型](docs/03-data-model.md)
- [安全设计](docs/04-security.md)
- [评测体系](docs/05-evaluation.md)
- [部署运维](docs/06-deployment.md)
- [API 规范](docs/07-api-spec.md)
- [演进路线](docs/08-roadmap.md)

## 10. 设计要点与代码落点

| 设计要点 | 代码落点 |
|---|---|
| 四层架构、受控工作流 | `orchestration/` + `api/` + `docs/02-architecture.md` |
| 意图分析与表路由 | `retrieval/` + `semantic/` |
| Schema 混合检索 68%→87% | `retrieval/` + `eval/` |
| SQL 自纠错、81% 准确率 | `sql/corrector.py` + `evaluation/` |
| 异步任务、WebSocket | `workers/` + `core/state_machine.py` |
| MySQL / ClickHouse 分层 | `infrastructure/` + `deploy/k8s/` |
| 安全沙箱、最小权限 | `execution/` + `security/` |
| 归因 Skill | `attribution/` |
| 评测门禁 | `evaluation/gate.py` + `eval/` |

## 11. 实现状态

| 模块 | 状态 | 说明 |
|---|---|---|
| 问数主链路、Schema 检索、SQL 校验、沙箱、WebSocket、归因 | ✅ 已实现（Demo） | 单机可跑，SQLite + Mock LLM |
| 管理 API、评测 API、管理控制台 | ✅ 已实现（Demo 数据） | 用于展示 API 形态和控制台交互 |
| MySQL / ClickHouse / Redis / MQ / LLM Gateway / Vector Store | 🔌 适配器接口 | 生产替换点，见 `infrastructure/` |
| 多租户、RBAC、配额、审计 | 🟡 基础实现 | 表结构/策略/接口已给出，完整租户隔离需接真实存储 |
| 语义层、指标血缘、模型灰度、在线反馈 | 🟡 部分/路线图 | 接口与文档已给出，按业务逐步落地 |
| K8s / Helm / Jenkins / Prometheus | 📦 示例模板 | 替换镜像、域名、密钥后使用 |

## 12. 路线图

- **V1（当前）**：受控问数主链路、Schema 检索、SQL 自纠错、沙箱、异步任务、归因、离线评测。
- **V2**：语义层治理、指标血缘、多租户、管理控制台、模型灰度、在线反馈。
- **V3**：复杂问题 Agent 规划、跨域归因、自动洞察、成本优化、跨集群容灾。

> 说明：仓库中的运行时 Demo 为了单机可跑，使用 SQLite、内存队列和 Mock LLM；生产架构通过 `infrastructure/`、`workers/`、`deploy/` 中的接口与清单替换为 MySQL、ClickHouse、Redis、MQ、vLLM。

## 13. Contributing & License

- 贡献指南：[CONTRIBUTING.md](CONTRIBUTING.md)
- 安全策略：[SECURITY.md](SECURITY.md)
- 实现状态：[docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md)
- License：[MIT](LICENSE)