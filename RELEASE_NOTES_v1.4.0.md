# AETHER v1.4.0 发布说明

AETHER v1.4.0 是本地/私有部署、单所有者、多项目隔离的可持续工作 Agent 工作台。它把技术研究、隔离编码、持久任务、审批预算、证据验收、记忆和技能评测放在同一条可审计产品路径上。

## 主要能力

- **研究与知识**：授权来源采集、BM25S + pgvector + BGE 混合检索、带来源版本和偏移的研究报告。
- **编码任务**：OpenHands 在有界 Linux 沙箱中生成补丁，独立验证器绑定产物、合同和可信测试。
- **可靠执行**：Temporal 持久工作流、暂停/恢复/取消、审批、预算预留、未知账单对账。
- **记忆与学习**：PostgreSQL 原生记忆、纠正/删除、Skill Lab 候选与独立评测。
- **控制台**：Next.js + REST/SSE，展示进度、证据、费用、失败和恢复。
- **安全边界**：单所有者认证、项目行级隔离、凭证分进程、外部写入默认关闭、评分器防伪。

## 本轮重要修复

- 系统审计第一轮 P0/P1/P2 回归套件入库并接入 Linux CI。
- F26 `live_ready` 使用运行证据、验收结论、所有者批准三条哈希记录。
- watch 通知、`last_run_at` 与制品原子提交。
- 技能提升量改为配对 McNemar 与 paired bootstrap。
- 评分收集超时、JUnit 实体攻击、pgvector 精度、SSE、离线 token 计数和检索缓存上限修复。
- Windows 中文环境规格检查显式使用 UTF-8。
- F26 只使用现场 BGE 编码器，live readiness 拒绝被忽略的运行时配置覆盖。
- 验收报告从白名单内的 bundle 读取 JUnit/binding，避免报告输入触发自身证据检查。

## 安装与升级

请按 `README.md` 的安装步骤执行。核心依赖：

- Python 3.13
- Node 24 / pnpm 10.18.2
- PostgreSQL 17 + pgvector
- Temporal
- Linux Docker（完整编码沙箱和集成测试）

升级前请停止领取新的编码作业，等待在途作业结束并结算；旧预留行缺少价格/版本时会被准入拒绝。备份和恢复流程见 `docs/10_operations.md`。

## 验收与证据

- `kernel_engineering`: `passed`
- `product_engineering`: `passed`
- `codegraph_enabled`: `passed`
- `live_ready`: 以最终 `STATUS.json` 和 F26 证据链为准
- `comparative_evidence`: 以最终 Hermes 对照报告为准；未运行时保持 `not_run`

完整命令、提交、产物哈希和剩余风险见 `reports/HANDOFF.md`。没有本机 Linux/Docker 时，可手动运行 GitHub Actions 的 `f26-live` 工作流；它从 secret 读取模型 Key 并上传证据 artifact，不会自动运行。

## 平台与限制

- 完整单元/集成测试需要 Linux；Windows 原生环境只运行规格、参考和前端子集。
- 云模型是显式配置的数据出口；未配置 Key 时 live 路径为 blocked，不冒充通过。
- 供应商未返回费用时保持 `cost_status=unknown`。
- 删除是 tombstone 和派生索引失效，不等于物理备份被抹除。
- 本版本不宣称优于 Hermes，除非独立对照实验给出可复算证据。

## 许可证

Apache-2.0，见 `LICENSE`。
