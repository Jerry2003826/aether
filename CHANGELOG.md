# Changelog

本文件记录 AETHER 的用户可见变化、工程修复和验收边界。详细决策见 `docs/DECISIONS.md`，执行证据见 `reports/HANDOFF.md`。

## v1.4.0 — 2026-12-01

### 新增

- 本地/私有部署、单所有者、多项目隔离的 Agent 工作台。
- 技术资料采集、BM25S + pgvector + BGE 混合检索、带来源的研究报告。
- Temporal 持久任务、审批、预算、取消、未知结果对账和故障恢复。
- OpenHands 隔离编码作业、独立补丁与可信测试验收。
- PostgreSQL 原生记忆、纠正/删除、主题跟踪、可解释推荐。
- Skill Lab 候选生成、独立评测、批准、部署与回滚。
- Next.js 控制台、REST/SSE 事件、成本与证据视图。
- CodeGraph 可选代码图谱接入。
- Apache-2.0 许可证、安全政策和贡献指南。

### 修复

- 系统审计第一轮 P0/P1/P2：记忆与研究资料分离、命令隔离、证据快照绑定、评分器防伪、迁移漂移、备份恢复、SSRF 与 MCP 边界等。
- F26 `live_ready` 改为运行证据、验收结论、所有者批准三条记录按哈希判定。
- watch 通知、`last_run_at` 与制品同一事务提交。
- 技能提升量改为配对 McNemar 检验与 paired bootstrap。
- 评分收集超时、JUnit 实体攻击、pgvector 精度、SSE 换行、离线 token 计数和检索缓存上限。
- Windows 中文环境下规格校验脚本显式使用 UTF-8。
- F26 只使用现场 BGE 编码器，live readiness 拒绝被忽略的运行时配置覆盖。
- 验收报告支持白名单 bundle 输入；新增手动 `f26-live` 验收工作流。

### 验收状态

- `kernel_engineering`: `passed`
- `product_engineering`: `passed`
- `codegraph_enabled`: `passed`
- `live_ready`: 以最终 `STATUS.json` 与 F26 证据链为准
- `comparative_evidence`: 以最终对照实验报告为准；未运行时保持 `not_run`

### 平台说明

- 控制面目标：Python 3.13、Node 24、PostgreSQL 17、Temporal。
- 完整编码沙箱和集成测试需要 Linux/Docker。
- Windows 原生环境可运行规格检查、参考测试和前端 typecheck；完整测试请使用 WSL2 或 Linux CI。
