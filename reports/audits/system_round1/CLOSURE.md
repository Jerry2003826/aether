# 系统审计第一轮 · 收口矩阵

审计基线：`d6ed382b539c8e03994b593e1cdc33a6dbdb207a`。本文件把第一轮 20 个根因映射到当前回归测试；最终是否通过以发布候选提交的 Linux integration CI 为准。

## 根因与回归测试

| ID | 当前回归测试 | 收口说明 |
|---|---|---|
| P0-01 | `tests/integration/test_system_p0_memory.py` | 记忆 claim 不再作为研究资料或验收证据；删除、更正、敏感度和 proposed 状态均有回归 |
| P0-02 | `tests/integration/test_system_p0_commands.py` | 单条控制台/记忆/技能命令失败不再毒化整批或 worker 主循环 |
| P1-01 | `tests/integration/test_system_p1_artifacts.py` | 逻辑产物去重、tombstone、重新上传和任务引用隔离 |
| P1-02 | `tests/integration/test_system_p1_retry.py` | 确定性活动错误有重试上限并进入 FAILED/NEEDS_REVIEW |
| P1-03 | `tests/integration/test_system_p1_order.py` | 同任务命令保序，取消后 resume 不会重新调用模型 |
| P1-04 | `tests/integration/test_sysfix_p1_04_unsent_reservation.py` | 未发送预留在重试时复用，不永久冻结 |
| P1-05 | `tests/integration/test_sysfix_p1_05_verifier_evidence.py` | 验收绑定生成时来源清单，矛盾资料不判 PASS |
| P1-06 | `tests/integration/test_sysfix_p1_06_grader_forgery.py`、R10 编码评分协议测试 | 候选不能伪造评分结果；后续 ADR-F44 进一步隔离评分、测试和候选进程 |
| P1-07 | `tests/integration/test_round1_p1_07_history_replay.py` | 旧工作流历史通过 patch 标记继续回放 |
| P1-08 | `tests/integration/test_round1_p1_08_migration_drift.py` | Alembic 与 bootstrap 的 head、预算表和授权一致 |
| P1-09 | `tests/integration/test_round1_p1_09_backup_restore.py`、`tests/integration/test_r7_crash_drill.py` | 备份/恢复覆盖数据库、产物和 Temporal 对账，不删数据 |
| P2-01 | `tests/integration/test_sysfix_p2_01_evidence_labels.py` | 运行模式、用量、价格来源和未知费用标签真实 |
| P2-02 | `tests/integration/test_system_p2_projection.py` | 公开合同哈希来自权威合同，终态不可改并写事件 |
| P2-03 | `tests/integration/test_system_p2_projection.py` | API 与 worker 并发写事件序号不碰撞 |
| P2-04 | `tests/integration/test_round1_p2_04_skill_lifecycle.py` | 技能晋升/回滚绑定审批、评测和版本 |
| P2-05 | `tests/integration/test_sysfix_p2_05_gateway_token.py` | 模型令牌绑定任务、租约和账本，结束后撤销 |
| P2-06 | `tests/unit/test_round1_p2_06_ssrf_and_mcp.py`、`tests/integration/test_system_p2_projection.py` | SSRF 网段、终态守卫和 MCP argv 边界 |
| P2-07 | `tests/integration/test_sysfix_p2_07_runner_cancel.py` | 取消确认容器消失后才是终态 |
| P2-08 | `tests/integration/test_round1_p2_08_bootstrap_passwords.py` | 重跑建库不轮换已有口令，显式轮换才换 |
| P2-09 | F10–F22 对应实现与测试 | 采集、编码、技能、控制台和 API 主路径已接通；未实现入口明确拒绝 |

## 复现套件入库

原始审计复现用例已从审计分支取回 `reports/audits/system_round1/repro/`，并在 `.github/workflows/ci.yml` 的 Linux integration job 中执行：

```sh
uv run --locked --no-build pytest -q reports/audits/system_round1/repro
```

原始失败输出仍保留在 `repro/output/`，用于证明基线确实失败；它们不是当前通过记录。2026-12-01 的最终 release CI `46481518647`（提交 `e75fc433e112b0ff8a47c2f1286495eff26130fb`）中，主集成套件 430 passed，审计 repro 48 passed、1 warning，无 skip/xfail。剩余旧用例已适配现行保留证据规则（删除同字节的 project_private 副本，不删除已成功任务答案）、P1-02 复用维护中的重试测试、P1-03 恢复原始命令顺序，并在重试前推进投递租约、为 Temporal 代理转发 `describe()`。

## 最终判定

发布候选提交 `e75fc433e112b0ff8a47c2f1286495eff26130fb` 的 CI `46481518647` 已同时满足：

- `tests/integration`：430 passed；
- `reports/audits/system_round1/repro`：48 passed，1 warning，无 skip/xfail；
- 无新增 skip、xfail 或放宽断言；
- `reports/HANDOFF.md` 已记录最终提交、命令、结果和剩余风险。

据此，第一轮 20 个根因的工程回归闭环记录为通过。`live_ready` 与比较研究证据不属于本工程闭环，仍分别保持 pending 和 not_run。
