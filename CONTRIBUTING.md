# Contributing

感谢你对 DataMind BI 的关注。这个仓库是脱敏参考实现，欢迎提交 issue、文档改进和可复现的 PR。

## 开发环境

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
```

## 提交前检查

- [ ] `python -m compileall -q src` 通过
- [ ] `pytest -q` 通过
- [ ] 新增/修改的接口有对应测试或文档
- [ ] 不提交密钥、客户数据、真实数据库连接
- [ ] PR 描述写清楚：背景、改动、验证方式

## 代码风格

- Python 3.10+，类型注解优先。
- 领域模型放 `domain/`，能力放 `retrieval/`、`sql/`、`execution/`，基础设施放 `infrastructure/`。
- 不在 Demo 路径里引入真实客户数据；示例数据放 `eval/` 或 `scripts/`。