# 部署与运维

## 1. 环境

| 环境 | 用途 | 数据 |
|---|---|---|
| dev | 开发自测 | 脱敏小数据 |
| staging | 集成/评测 | 脱敏全量 |
| prod | 生产 | 真实数据 |

## 2. K8s 拓扑

- `api`：3–20 副本，HPA。
- `ws-gateway`：3+ 副本，Redis Pub/Sub。
- `query-worker`：按队列扩容。
- `attribution-worker`：独立队列。
- `eval-worker`：低优先级。
- `mysql`：主从 + 备份。
- `clickhouse`：副本 + 分片。
- `redis`：哨兵/集群。
- `rabbitmq/kafka`：集群 + 死信。
- `ingress-nginx`：TLS、限流、灰度。

## 3. Helm

```bash
helm upgrade --install datamind-bi deploy/helm \
  --namespace datamind --create-namespace \
  -f deploy/helm/values.yaml
```

## 4. 发布

1. CI：单测 + 评测门禁 + 镜像扫描。
2. CD：滚动发布，readiness/liveness。
3. 灰度：按租户/流量比例。
4. 回滚：镜像 + Prompt/模型版本回滚。

## 5. 监控告警

| 指标 | 告警 |
|---|---|
| API 5xx | > 1% 持续 5 分钟 |
| P95 延迟 | > 10s 持续 10 分钟 |
| 队列积压 | > 1000 或 > 5 分钟 |
| ClickHouse 慢查询 | > 5s |
| 任务失败率 | > 5% |
| 租户配额 | > 80% |

## 6. 容灾

- MySQL 主从切换，定期备份。
- ClickHouse 副本，跨可用区。
- Redis 哨兵/集群。
- MQ 镜像队列/多副本。
- 对象存储跨区复制。
- 每年至少一次故障演练。