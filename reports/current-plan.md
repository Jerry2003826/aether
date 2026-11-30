# 当前执行计划：AETHER v1.4.0 发布收尾

## 任务与目标

- 任务 ID：`release-v1.4.0`
- 目标：审查并合并 PR #32，闭环系统审计，跑通最终提交的全量工程门禁与 live 验收，补齐文档、License 和发布材料，形成可复现的 v1.4.0 发布。
- 当前分支：`release/v1.4.0`
- 起始基线：`d20de3b`（PR #32 head），上游 `main` 为 `8e90c91`。

## 相关合同与权威文档

- `AGENTS.md`
- `docs/00_FREEZE.md`
- `docs/01_product.md`
- `docs/11_delivery.md`
- `docs/DECISIONS.md`（ADR-F50～F53）
- `tasks/backlog.yaml`
- `STATUS.json`
- `reports/HANDOFF.md`
- `reports/audits/system_round1/`

## 拟修改路径

- `reports/current-plan.md`
- `reports/HANDOFF.md`
- `STATUS.json`
- `README.md`
- `MASTER_SPEC.md`
- `LICENSE`
- `CHANGELOG.md`
- `SECURITY.md`
- `CONTRIBUTING.md`
- `RELEASE_NOTES_v1.4.0.md`
- 以及门禁/live 验收暴露的真实缺陷所需的最小代码与测试路径。

## 可复现测试命令

```text
make check-pack
make test-reference
make test-unit
make test-integration
make test-security
make acceptance-report
pnpm typecheck
python scripts/doctor.py --require-services
python scripts/run_f26_acceptance.py --out reports/f26_acceptance_result_<HEAD>.json
python scripts/run_live_task_check.py --out reports/live_task_check.json
python scripts/run_hermes_compare.py
```

## 进度

- [x] 读取仓库规则、冻结范围、产品定义、交付状态和交接记录。
- [x] 确认主分支 CI 为 success，PR #32 为 open 且 CI 为 success。
- [x] 创建 `release/v1.4.0` 分支，基线为 PR #32 head `d20de3b`；已创建发布 PR #33。
- [ ] 文档提交 CI 全绿后合并 PR #33，并关闭 PR #32 / PR #13。
- [x] 完成 PR #32 独立代码审查；发现 1 个阻塞项和 5 个非阻塞风险。
- [x] 准备 Python 3.13、uv、pnpm 环境。
- [ ] 准备 Docker/PostgreSQL/Temporal 环境（WSL2 未启用，见阻塞）。
- [x] 运行全量工程门禁并修复失败（CI `46481518647` / `e75fc43` 全绿）。
- [x] 重跑系统审计复现套件并闭环 P0/P1/P2（48 passed，无 skip/xfail）。
- [ ] 在最终 head 运行 F26 与 live task check（缺 Linux/Docker/Key，已记录外部阻塞）。
- [x] 运行 Hermes 对照实验或记录外部阻塞（缺 Linux/Docker/Key，保持 not_run）。
- [x] 补齐 License、CHANGELOG、SECURITY、CONTRIBUTING、发布说明。
- [x] 增加手动 `f26-live` GitHub Actions 工作流，支持从 secret 读取 Key 并上传证据 artifact。
- [x] 干净克隆复现安装与启动（Windows 可运行子集）。
- [x] 更新 STATUS/HANDOFF，准备 v1.4.0 tag 与 Release（tag/Release 未执行）。

## 实际结果

- `git diff --check main...origin/cloud/r11-flake`：通过。
- PR #32 变更规模：74 个文件，3385 insertions，227 deletions。
- 安装 uv 0.13.10，创建项目 `.venv`，Python 3.13.18。
- `uv sync --locked --no-build`：成功，172 个包。
- `make check-pack` 等价命令：首次因 Windows GBK 默认编码失败；修复为显式 UTF-8 后通过（28 任务、26 核心、50 API 操作）。
- `make test-reference` 等价命令：77 项全部通过（新增 bundle 精确字节回归）。
- `pnpm install --frozen-lockfile` 与 `pnpm typecheck`：通过。
- Gitleaks 8.30.1（Windows x64，sha256 已核对）：`no leaks found`。
- Windows 原生单元测试收集失败：86 个 collection error，根因是项目依赖 Linux 的 `fcntl`、`O_DIRECTORY`、Unix socket；不是产品断言失败。
- 添加 Apache-2.0 `LICENSE`，`pyproject.toml` 增加许可证元数据，`uv lock --check` 通过。
- 新增 `CHANGELOG.md`、`SECURITY.md`、`CONTRIBUTING.md`、`RELEASE_NOTES_v1.4.0.md`，README 增加社区/发布链接和 Windows 测试说明。
- 将系统审计第一轮 `repro/` 回归套件从审计分支取回，并加入 Linux integration CI；P1-02 复现已按修复后的确定性失败不变量更新。
- 提交 `a393fb2` 触发 CI run `46458483630`：`windows-pack` 与 `pack-and-unit`（unit、真实 PG contract、web typecheck）通过；integration 为 428 passed / 2 failed，失败均为 Tor 容器构建。上游 trixie index 已移除旧 Tor 包，固定版本前移到 `0.4.9.17-1~d13.trixie+1` 并更新 deb sha256（ADR-F57）。
- 提交 `d6695ad` 更新审计文件摘要；提交 `6d00706` 更新 P1-02 审计回归；提交 `d342237` 更新交付状态与审计测试入口。
- 发布 PR #33 已创建。最终 CI run `46481518647`（`e75fc433e112b0ff8a47c2f1286495eff26130fb`）三个 job 全绿：`windows-pack` 通过；`pack-and-unit` 包含 77 项参考测试、1339 项单元测试、5 项真实 PG 契约测试和 web typecheck；`integration` 包含主集成 430 passed、审计 repro 48 passed，`doctor --require-services` 通过。审计 repro 无 skip/xfail。
- 审计旧用例已按现行合同闭环：P1-01 删除同字节 `project_private` 副本而不删已成功任务答案；P1-02 复用维护中的重试测试；P1-03 恢复原始命令顺序，并在重试前推进投递租约、为 Temporal 代理转发 `describe()`。
- `pnpm build` 生产构建通过。
- 独立审查阻塞项已修：F26 改为只调用现场 BGE 编码器，`acceptance_report` 拒绝 `config/`、`evals/`、`contracts/` 下被忽略的运行时输入（ADR-F55）。
- 非阻塞风险已修：镜像准备阶段不再套用角色停滞阈值（ADR-F56）；放宽 blocking readline 测试的 50ms 时序容差；集成测试清理 bootstrap secret；UUID 形式先规范化再查询；`make acceptance-report` 改为从白名单内的 `reports/f26_acceptance_result_bundle.json` 读取 JUnit/binding，临时 JUnit 放仓库外，避免报告输入自己触发证据白名单。
- 在临时目录干净克隆 `release/v1.4.0@d342237`：`uv sync`、`verify_freeze`、76 项参考测试、`pnpm install` 和 `pnpm typecheck` 全部通过。
- 尝试在 Windows 运行 `scripts/run_f26_acceptance.py`，在导入阶段因 `fcntl` 缺失失败；未生成 blocked 结果文件，未调用模型。F26/Hermes live 验收仍需 Linux/Docker 与模型变量。

## 阻塞

- Windows 10 的 WSL 与 VirtualMachinePlatform 功能均为 Disabled；完整 Linux 单元/集成测试需要在 WSL2/Linux CI 运行。
- Docker Desktop 未安装，PostgreSQL/Temporal 本机服务未启动。
- `AETHER_LIVE_MODEL_KEY/BASE/ALIAS` 均未设置；F26 与 Hermes live 实验当前只能记录 blocked，不能伪造通过。
- 真实 Key 不得写入仓库、聊天记录或 GitHub secrets。

## 新发现与决策

- 仓库规则要求每个任务维护 `reports/current-plan.md`，本文件按该要求创建。
- 远端 PR #32 已包含 ADR-F50～F53 和大量测试稳定性修复，但合入前仍需独立审查和最终 head 门禁。
- Windows 中文环境的规格校验失败是真实兼容性缺陷，已作为 ADR-F54 修复：`verify_freeze.py` 与参考测试显式 UTF-8。
- 系统审计 `repro/` 只存在于草稿 PR #13 分支；已取回作为回归套件并接入 CI，避免审计结论只停留在旧文档。
- 合并 PR #33 与关闭旧 PR 按用户明确授权执行；tag/Release 仍需真实 live 证据与单独决定，当前不执行。
