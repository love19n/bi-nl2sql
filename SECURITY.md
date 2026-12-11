# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| 1.x | ✅ |

## Reporting a Vulnerability

请通过 GitHub 的 **Private vulnerability reporting** 或 Security Advisory 联系维护者，不要在公开 issue 中披露可利用细节。

报告时请尽量包含：

- 影响范围（接口/模块）
- 复现步骤
- 是否涉及 SQL 执行、租户越权、Prompt 注入或数据泄漏
- 建议的修复方向

## Scope

本项目是脱敏参考实现，默认不包含真实客户数据。重点安全边界：

- SQL 沙箱与 AST 白名单
- 租户隔离与 RBAC
- Prompt 注入与输出脱敏
- 模型/工具调用的权限与审计

请勿在 issue/PR 中提交真实数据库连接、密钥或客户数据。