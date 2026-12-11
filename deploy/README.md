# Deploy Examples

`deploy/` 下的 K8s、Helm、Nginx、Prometheus 配置是**示例模板**，用于展示生产部署形态，不是开箱即用的生产清单。

使用前请替换：

- 镜像仓库：`registry.example.com/datamind/*`
- 域名与 TLS：`bi.example.com`、`datamind-tls`
- 密钥：数据库密码、模型 API Key、JWT Secret
- 存储类、副本数、资源配额
- ClickHouse / MySQL / Redis / MQ 的实际连接信息

生产上线前还需要：网络策略、备份恢复、灰度发布、容量压测、安全扫描和故障演练。
