# Implementation Status

本仓库是脱敏参考实现，不是完整生产系统。下面明确区分“已实现”“适配器接口”“路线图”，避免把设计目标误认为线上能力。

## ✅ 已实现（Demo 可跑）

| 模块 | 文件 | 说明 |
|---|---|---|
| FastAPI 接入层 | `src/bi_nl2sql/main.py` | REST + WebSocket |
| 受控工作流 | `src/bi_nl2sql/workflow.py` | 任务状态机、事件、重试 |
| 意图解析 | `src/bi_nl2sql/sql_pipeline.py` | 规则/词典为主 |
| Schema 混合检索 | `src/bi_nl2sql/retrieval.py` | 向量哈希 + BM25 + 词典 + RRF + 剪枝 + Join |
| SQL 生成/校验/纠错 | `src/bi_nl2sql/sql_pipeline.py` | Mock LLM + SQLGlot + 有界重试 |
| 沙箱执行 | `src/bi_nl2sql/sql_pipeline.py` | SQLite 只读 + 超时 |
| 归因 | `src/bi_nl2sql/attribution.py` | 确定性贡献度计算 |
| 管理/评测 API | `src/bi_nl2sql/api/` | Demo 数据 |
| 管理控制台 | `admin-console/` | Demo 数据，可接真实 API |
| 评测数据集/门禁 | `eval/`、`src/bi_nl2sql/evaluation/` | 样例数据集 |

## 🔌 适配器接口（生产替换）

- `infrastructure/mysql.py`：租户/元数据/任务/经验库 Repository。
- `infrastructure/clickhouse.py`：只读分析库客户端与资源限制。
- `infrastructure/redis.py`：缓存、分布式锁、事件流。
- `infrastructure/llm_gateway.py`：模型路由、Token 预算、fallback。
- `retrieval/vector_store.py`：FAISS / Milvus 适配器。
- `workers/`：MQ Consumer 骨架。

## 🟡 部分实现 / 路线图

- 完整多租户物理隔离、指标血缘治理、模型灰度、在线反馈闭环。
- 生产级语义层审批、跨集群容灾、计费与配额中心。

## 📦 示例模板

- `deploy/k8s/`、`deploy/helm/`、`deploy/nginx/`、`deploy/observability/`、`Jenkinsfile`。
- 替换镜像、域名、密钥、存储类后使用。

## 数据说明

- 所有 Schema、订单、指标、评测样本均为合成数据。
- 不包含真实客户数据、数据库连接或密钥。