# 参与开发

感谢你对 AETHER 的兴趣。本仓库是本地/私有部署、单所有者的 Agent 工作台。提交改动前请先阅读 `AGENTS.md`、`docs/00_FREEZE.md` 和当前 `reports/current-plan.md`。

## 开发环境

- Python 3.13（由 `uv` 管理，不要修改系统 Python）
- Node 24
- pnpm 10.18.2
- PostgreSQL 17 + pgvector
- Temporal
- Docker（完整编码沙箱与集成测试需要 Linux 容器）

```sh
uv sync --locked --no-build
corepack prepare pnpm@10.18.2 --activate
cd apps/web
pnpm install --frozen-lockfile
```

完整单元/集成测试依赖 Linux 语义（`fcntl`、`O_DIRECTORY`、Unix socket 等）。Windows 上请使用 WSL2 或 Linux CI；Windows 原生 Python 只能运行规格检查、参考测试和前端 typecheck 等子集。

## 工作方式

1. 从最新 `main` 创建任务分支。
2. 在 `reports/current-plan.md` 记录任务目标、相关合同、拟改路径和测试命令。
3. 先写能复现问题的失败测试，再做最小修复。
4. 不削弱验收、不用 skip/xfail 掩盖失败、不把未运行写成通过。
5. 架构或合同层修正写入 `docs/DECISIONS.md`，并同步受影响测试和 `MASTER_SPEC.md`。
6. 更新 `STATUS.json` 与 `reports/HANDOFF.md`，记录真实命令、结果、产物哈希和剩余风险。

## 常用检查

```sh
make check-pack
make test-reference
make test-unit
make test-integration
make test-audit
make test-security
make acceptance-report
cd apps/web && pnpm typecheck
```

集成测试需要：

```sh
export AETHER_REQUIRE_SERVICES=1
export AETHER_ADMIN_DATABASE_URL='postgresql://postgres:...@127.0.0.1:5432/postgres'
export AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233
```

`make acceptance-report` 会读取 `STATUS.json`，并优先读取 `reports/f26_acceptance_result_bundle.json`。bundle 的 `kind` 为 `f26_acceptance_bundle`，包含 `junit` 文本和 `binding` 对象；JUnit 临时文件放在仓库外，避免报告输入自己触发证据白名单检查。binding 必须与 JUnit 属性、当前提交和 F26 证据链一致；手改 `STATUS.json` 不能替代证据。没有 bundle 时回退到 `reports/junit.xml`，此时 live readiness 保持 pending。

## 提交规范

- 一个提交只做一件可解释的事。
- 提交信息使用中文或英文均可，但必须说明“改了什么、为什么改”。
- 不提交 `.env`、`secrets/`、真实 Key、数据库口令、会话 cookie 或私有资料。
- 不自动推送、打 tag 或发布 Release；这些动作由维护者明确执行。

## 行为准则

保持技术讨论基于事实和可复现证据。尊重隐私，不公开他人数据、凭证或未修复漏洞。
