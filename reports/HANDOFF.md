# 交接

## 当前交接（分支 `release/v1.4.0`，验证代码 `e75fc43`，2026-12-01）

目标：在 PR #32 基础上完成 v1.4.0 发布收尾。`main` 仍停在 `8e90c91`；本分支基于 PR #32 head `d20de3b`，发布 PR #33 的最终工程门禁已全绿，尚未合并或打 tag。本次文档提交只记录 CI 与审计闭环结果。

### 已完成

- 审查 PR #32 的 74 个变更文件、3385 insertions/227 deletions；sys01 原子性未发现阻塞问题。后续验收 bundle 的自触发白名单与 Windows 换行两个阻塞项也已修复并由独立复审确认关闭。
- 修复独立审查的阻塞项：F26 只调用现场 BGE 编码器，不再读取 `config/retrieval/measured.json`；`acceptance_report` 拒绝 `config/`、`evals/`、`contracts/` 下被忽略的运行时输入（ADR-F55）。
- 修复镜像准备静默构建超过 75 秒被误判停滞的问题；镜像准备仍受自己的 timeout 约束（ADR-F56）。
- 放宽 blocking readline 测试的时序容差；集成测试清理 bootstrap secret；UUID 的 `urn:uuid:` 形式先规范化再查询；`make acceptance-report` 改为从白名单内的 `reports/f26_acceptance_result_bundle.json` 读取 JUnit/binding，临时 JUnit 放在仓库外，避免报告输入自己触发证据白名单。
- 修复 Windows 中文默认 GBK 导致规格校验失败的问题，所有规格文本显式 UTF-8（ADR-F54）；新增 `windows-pack` CI job。
- 添加 Apache-2.0 `LICENSE`、`CHANGELOG.md`、`SECURITY.md`、`CONTRIBUTING.md`、`RELEASE_NOTES_v1.4.0.md`，`pyproject.toml` 增加许可证元数据。
- 系统审计第一轮 `repro/` 回归套件取回仓库并接入 Linux integration CI；新增 `reports/audits/system_round1/CLOSURE.md` 与 `make test-audit`。
- 增加手动 `f26-live` GitHub Actions 工作流：只读 secret `AETHER_LIVE_MODEL_KEY`，支持 repository variables 配置根地址/别名，上传 F26 证据 artifact；不会自动运行。
- 更新 `STATUS.json`、README 和当前计划，明确 `live_ready` 仍为 pending。

### 实际命令与结果

Windows 主机、Python 3.13.18、uv 0.13.10、Node 24.12.0、pnpm 10.18.2：

```text
python -m uv sync --locked --no-build --python 3.13
python -m uv run --locked --no-build --python 3.13 python scripts/verify_freeze.py
python -m uv run --locked --no-build --python 3.13 python -m unittest discover -s tests -p 'test_*.py' -v
corepack pnpm install --frozen-lockfile
corepack pnpm typecheck
corepack pnpm build
gitleaks 8.30.1 detect --source . --config .gitleaks.toml --redact --no-banner
python -m uv run --locked --no-build --python 3.13 python scripts/doctor.py --require-services
```

结果：规格检查通过（28 任务、26 核心、50 API 操作）；参考测试 77 项通过（新增 bundle 精确字节回归）；web typecheck 和生产构建通过；Gitleaks 无泄漏。`doctor --require-services` 正确报告 PostgreSQL/Temporal/Docker 未配置并退出 1。Windows 原生全量单元测试收集失败于 `fcntl`/`O_DIRECTORY`/Unix socket，属于平台边界，不记为产品失败。

干净克隆复现：临时目录克隆 `release/v1.4.0@d342237`，`uv sync`、`verify_freeze`、76 项参考测试、`pnpm install`、`pnpm typecheck` 全部通过。

CI：

- run `46458483630`（`a393fb2`）：`windows-pack` 与 `pack-and-unit`（unit、真实 PG contract、web typecheck）通过；integration 为 428 passed / 2 failed，失败均为 Tor 容器构建。上游 trixie index 已移除旧 Tor 包，固定版本前移到 `0.4.9.17-1~d13.trixie+1` 并更新 deb sha256（ADR-F57）。
- run `46459303590`（`d342237`）：`windows-pack` 通过；Linux unit/integration 仍在运行。
- `5b69126` 修复验收 bundle 自触发白名单，`e695751` 进一步按精确 UTF-8 字节写 JUnit；独立复审确认无剩余阻塞。
- CI `46481518647`（`e75fc433e112b0ff8a47c2f1286495eff26130fb`）：`windows-pack`、`pack-and-unit`、`integration` 三个 job 全部通过。`pack-and-unit` 包含 77 项参考测试、1339 项单元测试、5 项真实 PostgreSQL 契约测试和 web typecheck；`integration` 包含主集成 430 passed、审计 repro 48 passed，以及 `doctor --require-services` 通过。审计 repro 无 skip/xfail；剩余 P1-03 旧用例已补齐投递租约推进和 Temporal 工作流代理的 `describe()` 转发。

### 阻塞与边界

- Windows 10 的 WSL 与 VirtualMachinePlatform 均为 Disabled，Docker Desktop 未安装；本机不能跑 Linux 集成、审计 repro、F26 或 Hermes live。
- `AETHER_LIVE_MODEL_KEY/BASE/ALIAS` 均未设置。尝试在 Windows 运行 F26 脚本在导入 `fcntl` 时失败，未生成 blocked 结果、未调用模型。
- `live_ready` 保持 pending，`comparative_evidence` 保持 not_run；不得把旧 HEAD 的 F26 结果当作当前提交证据。
- 没有自动合并 PR、push main、打 tag 或发布 Release。

### 下一步

1. 等本次文档提交的 CI 通过后合并 PR #33，并关闭已被替代的 PR #32 与 draft PR #13。
2. 在 Linux + Docker + 模型 Key 环境重跑 F26、live task check 和 Hermes 对照；`live_ready` 保持 pending，`comparative_evidence` 保持 not_run。
3. 记录最终 JUnit/binding，运行 `make acceptance-report`，更新 `STATUS.json` 与本交接。
4. 真实 live 证据齐备后再决定是否创建 v1.4.0 tag/Release；当前没有执行 tag 或 Release。

## 上一交接（分支 `cloud/r11-flake`，代码 `0ce129d`，2026-10-22）

对照 `origin/main` 的 `8e90c91`。`origin/fix/r11-gpt-review` 的 `f7c3cd6` 是本分支的祖先。本文件只记交接，不改产品行为。`STATUS.json` 与 `tasks/backlog.yaml` 未改。`readiness.live_ready` 仍是 pending。下面各节是更早的交接，保留原样。

### 这一批已经完成的内容

相对 main 共 67 个提交，到代码头 `0ce129d`。分两段。

GPT Pro 审查已落地的修复（`5fa4c64` 至 `f7c3cd6`，以及其后仍属于这批评审的提交）：

- F26 `live_ready` 改为三条记录：运行证据、验收结论、所有者批准，按 sha256 逐级算出。证据白名单只有 `reports/f26_acceptance_result*.json` 和 `reports/HANDOFF.md`。白名单以外的改动（含 `STATUS.json`）让 `live_ready_state` 回到 pending。决定是 ADR-F50。
- sys01：一次 watch 运行的通知、`last_run_at` 与 watch-run 制品在同一事务提交或一起回滚。`trigger_watch` 的 `store` 是必填关键字参数。
- 技能提升改为同一组任务的配对比较：statsmodels McNemar 精确检验，SciPy 固定种子的配对 BCa bootstrap（ADR-F51）。统计库改为评分时再导入。退化数据的警告转成 `SkillEvalError(non_finite)`。ADR-F32 的 `live_ready` 判定方式由 ADR-F50 取代，取代关系表已登记。
- 收集阶段超时逐条记失败，整次运行的 deadline 仍是上限（ADR-F52）。
- 评分容器的 JUnit 先用标准库 expat 拒绝 DOCTYPE、实体声明和外部实体，再交给 ElementTree。
- retention 检索缓存改为 `cachetools.TTLCache`（上限 1024，TTL 600 秒）。
- 模型输入 token 计数接入 LiteLLM `token_counter`，预留取字节估算与精确值的较大值。
- 向量字面量改用 pgvector-python 的 `Vector`，按 float32 往返。
- 模型 SSE 改用 httpx-sse，支持 CRLF、LF、单独 CR、开头 BOM 和多行 data。
- 账本契约测试用 testcontainers 跑在真实 PostgreSQL 上。并发预留的 barrier 有超时。
- `running_postgres_image` 从运行中容器的 RepoDigests 核对 `images.lock.json`。
- 集成会话开始时预建 OpenHands 沙箱镜像。
- `test_coding_model_relay` 每个用例开始前清掉 `AETHER_LIVE_MODEL_KEY`、`AETHER_LIVE_MODEL_ALIAS`、`AETHER_LIVE_MODEL_BASE`。
- `scripts/run_f26_acceptance.py --out` 接受 `reports/f26_acceptance_result_<当前 HEAD 前缀>.json`。

集成测试不稳定用例（基线 `origin/wip/r11-flake`，从 `c0c0f98` 到 `0ce129d`）：

- 等待期限用 `time.monotonic()`。两次检查隔得久，直接计入期限。产品代码和测试代码里都没有 ActiveClock / ActiveDeadline。
- worker 启动预算集中在 `startup_budget`：单角色就绪 60 秒、健康检查 15 秒、停滞 75 秒、三个角色加 Temporal 30 秒加 worker 收尾 60 秒，总上限 315 秒。镜像准备在总上限之外。进程退出或 start-failed 立即失败。慢启动钩子只由测试注入的 `role_hook` 打开，默认关闭。
- 角色标准输出由一条泵线程读取。就绪之后这条线程自己丢掉后续输出，读到结尾就退出。角色退出后不留丢弃线程。
- 非 UUID 的产物 id 在查询前返回 `not_found`。`uuid.UUID` 对象进入查询。
- 控制台按 Next.js 自己的 Ready 行等待，停滞和总时长引用启动预算常量。
- r7 异步失败测试在租约丢失后续跑排队的 coding job，直到作业离开开放状态。产品里的编码租约仍是 PostgreSQL `now()` 加 30 秒。
- 网关关闭 LiteLLM 的 Hugging Face 分词器下载；离线时按字节估算（ADR-F53）。`MASTER_SPEC.md` 已按 `scripts/rebuild_spec.py` 写回。
- 11 线程竞争测试的 Barrier 超时改为可传参，并设为 2 秒。
- 控制台命令被标 FAILED 时打印一行 `aether-console-command-failed`。
- SSE 只有 event、没有 data 时，两个读取器都跳过。这是覆盖测试，产品解析已在 httpx-sse 那次修改里。

`live_research` 的 1800 秒活动预算仍按墙钟计算，本批没有改。

### 红测与修复

审查与库替换：

| 红测 | 修复 | 内容 |
|---|---|---|
| `5fa4c64` | `3674e50` | F26 三条记录算出 `live_ready` |
| `c467190`、`be1cfc5` | `c7c2f45`、`2e2dcba` | sys01 通知、`last_run_at`、制品同一事务 |
| `76ad63f` | `0a62c15` | 配对 McNemar 与 bootstrap |
| `f04f173` | `b20c9de` | bootstrap 警告转 `non_finite` |
| `c4b3c99` | `259b48e` | 统计库延迟导入 |
| `4658656` | `b3f2aeb` | 收集阶段超时逐条失败 |
| `1c97f48` | `ec8bb9c` | JUnit 拒绝 DOCTYPE 与外部实体 |
| `a6a1c19` | `5f8e2c6` | 检索缓存上限与 TTL |
| `b9b90c9` | `1dc5d5d` | LiteLLM `token_counter` |
| `c7019da` | `4033f7e` | pgvector `Vector` |
| `3a5758e` | `565299d` | httpx-sse |
| `2de7741` | `8fe7765` | 真实 PostgreSQL 上的账本契约 |
| `9e6a217` | `d2ecfc1` | 并发预留 barrier 超时 |
| `ba48771` | `f7c3cd6` | 运行中的 Postgres 镜像摘要 |
| `46bcaf2` | `a4867ab` | 会话开始前预建 OpenHands 镜像 |
| `5b957aa` | `1119110` | 编码中继测试清掉宿主模型环境变量 |
| `d7ee683` | `a0252f8` | F26 `--out` 直接写成证据文件名 |

集成不稳定用例：

| 红测 | 修复 | 内容 |
|---|---|---|
| `c0c0f98` | `3e5bd5a` | 启动预算、阶段日志、仅测试注入的放慢钩子 |
| `61f9595` | `f103c90` | 离线时不下载 Hugging Face 分词器 |
| `fc97dc8` | `6f1e2be` | r7 续租失败后继续跑到终态 |
| `abca80f` | `d5bc2a0` | 控制台 FAILED 诊断行 |
| `c8073dc` | `31abf7e` | 当时引入 ActiveDeadline |
| `2275ce9`、`ff582a1` | `c1938fd` | 撤掉 ActiveDeadline；阻塞 readline 与单调钟间隔都计入 `time.monotonic()` 期限 |
| `59923ef` | `3717a3d` | 非 UUID 在查询前 `not_found` |
| `9c7e352` | `636e64b` | 控制台按 Next.js Ready 行等待 |
| `3a7279c` | 同一提交 | 慢启动用两次 monotonic 之差，仍须超过 100 秒 |
| `d8347c3` | `09d7da3` | 角色退出后不留读取线程 |
| `ad01875` | `41ec0f9` | `uuid.UUID` 对象进入查询 |

`d8c2c6e`（SSE event-only）和 `13e2501`（Barrier 超时 2 秒）提交时即为通过，没有单独的失败提交。`2daee6c` 去掉结算断言里不再使用的 detail 拼接。`b5550a7` 重写 `MASTER_SPEC.md`。`f912d22` 与 `0ce129d` 是交接记录。

### 门禁证据

审查两条建议（读取线程、`uuid.UUID`）落地之后，在本仓库对照 CI 的 pack-and-unit：

```sh
uv run --locked --no-build python scripts/verify_freeze.py
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'
uv run --locked --no-build pytest -q tests/unit
uv run --locked --no-build pytest -q tests/contract
cd apps/web && pnpm typecheck
```

冻结检查通过。参考套件 76 OK（1.657s）。单元 1328 passed（784.53s）。契约 5 passed（4.23s）。网页 `tsc --noEmit` 通过。gitleaks 8.30.1（官方包，sha256 `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`）对 `0ce129d` 的历史扫描 `no leaks found`。密钥检索只命中测试夹具里的公开示例 `AKIAIOSFODNN7EXAMPLE`（`tests/unit/test_detect_secrets_scan.py`）。

五条曾不稳定的集成用例各跑 10 轮，每轮 5 passed：

- `tests/integration/test_sys01_followup.py::test_fetch_failures_reach_a_terminal_state`
- `tests/integration/test_sys01_followup.py::test_url_allowlist_and_redirects`
- `tests/integration/test_worker_process.py::test_documented_worker_consumes_http_commands_without_duplicate_effects`
- `tests/integration/test_live_research.py::test_length_truncated_research_answer_is_not_accepted`
- `tests/integration/test_r11c_worker_startup.py::test_a_slow_but_progressing_worker_start_is_waited_for`

第 8 轮墙钟比单调钟多走 324.668 秒，用例仍通过。

干净 clone `/tmp/aether-clean` 在 `3a7279c` 上跑全量集成。墙钟与单调钟之差不超过 0.001 秒的三轮计入：

```text
1 failed, 429 passed, 1 warning in 1160.62s (0:19:20)
1 failed, 429 passed, 1 warning in 1118.81s (0:18:38)
1 failed, 429 passed, 1 warning in 1159.60s (0:19:19)
```

唯一失败是 `test_threat_browser_container.py::test_one_shot_containers_only_reach_tor_and_are_removed`。另两轮墙钟相对单调钟多走 32.954 秒和 991.754 秒，不作数。32.954 秒那轮还多失败了 `test_large_token_rounds_extend_the_reservation_and_settle_actual_usage`（作业停在 ACTIVE，与 PostgreSQL `now()` 租约一致）。

`b5550a7` 只重写阅读版规格。审查两条建议之后，相关集成 5 passed（215.94s）：documented worker、慢启动、不可达 Temporal、两条 OpenHands 网关结算。

CI：推送 `0ce129d` 的 workflow [39795524507](https://github.com/Jerry2003826/aether/actions/runs/39795524507)。pack-and-unit 通过（job 119881795964）。integration 失败（job 119881796464），停在安装 Hermes，集成测试本身没有跑到。

### 已知风险

- `live_research` 的 1800 秒活动预算按墙钟计算：打开的 `task.active` 区间用 `task_events.created_at` 对 `datetime.now(UTC)`。墙钟一次跳过 1800 秒会变成 `budget_exhausted`。要等用户决定改不改。本批保持原样。
- Tor 夹具超时仍在。三轮计入的全量集成都失败在 `test_one_shot_containers_only_reach_tor_and_are_removed`（`tor` 没有打开，夹具超时）。这是合并前就有的基线失败。
- Hermes 下载会报 HTTP 429。`0ce129d` 的 integration 日志是 `hermes archive download failed after 5 attempts: HTTP 429`。当时打包与单元测试已经通过。

编码租约仍是 PostgreSQL `now()` 加 30 秒。虚拟机暂停把墙钟向前拨时，租约会到期；测试靠再次路由把作业跑完。上面不作数的那一轮已经出现过 ACTIVE 残留。

### 下一步

1. 重跑 integration，并确认结果为绿。`0ce129d` 的 integration 停在「Install pinned Hermes and probe it」：`hermes archive download failed after 5 attempts: HTTP 429`（workflow [39795524507](https://github.com/Jerry2003826/aether/actions/runs/39795524507)，job 119881796464）。同一轮 pack-and-unit 已通过。本交接推上去之后 CI 会再跑，要确认的是 integration 全绿。
2. 合并前重跑 Security/Approval。目前结论是 NEUTRAL。
3. 等用户决定三件事，决定之前保持现状。`live_research` 的 1800 秒活动预算仍按墙钟计算（`task_events.created_at` 对 `datetime.now`）。`role_http` 是否换成 Uvicorn：现在是 `services/worker/aether_worker/role_http.py` 里绑在 `127.0.0.1` 的纯 TCP（`RoleHTTPServer`），不用 `http.server`。是否删除 wip 备份分支：远端仍有 `wip/r11-flake`、`wip/r11-racetimeout`、`wip/r11c-399fc7f`、`wip/orchestrator`，本批没有删除任何分支。
4. 合并之后再找 GPT Pro 做一轮外部审核。
5. GPT 之前列出的待办，本批没有再追加功能。live_ready 的判定代码：ADR-F50（红测 `5fa4c64`，修复 `3674e50`）已改成运行证据、验收结论、所有者批准三条记录；旧交接里「结果文件自身 `live_ready` 必须为 true，并且 `git_commit` 等于当前提交」已由 ADR-F50 取代；当前 HEAD 没有新的现场证据，`readiness.live_ready` 仍是 pending。HANDOFF 输出路径的说明：`d7ee683` / `a0252f8` 已让 `scripts/run_f26_acceptance.py --out` 接受 `reports/f26_acceptance_result_<当前 HEAD 前缀>.json`，说明写在下面「F26 正式验收重跑」一节，合并后的新 head 要再核对这段说明和脚本是否一致。`test_coding_model_relay` 的环境变量隔离：红测 `5b957aa`，修复 `1119110`，模块级 autouse 在每个用例前清掉 `AETHER_LIVE_MODEL_KEY`、`AETHER_LIVE_MODEL_ALIAS`、`AETHER_LIVE_MODEL_BASE`，下一轮确认没有漏掉的变量。sys01 和 role_http：通知、`last_run_at` 与 watch-run 制品已同一事务提交（红测 `c467190`、`be1cfc5`，修复 `c7c2f45`、`2e2dcba`）；role_http 换不换 Uvicorn 见第 3 条，本批没有改 `role_http.py`。
6. F00–F27 里剩下没做完的部分。`tasks/backlog.yaml` 和 `STATUS.json`（as_of 2026-10-20）把 F00–F27 的工程状态都标成 done，本批没有改这两份文件。还不能写成通过的是：`readiness.live_ready` 是 pending，`f26.live_ready` 与 `f27.live_ready` 是 false，现场验收证据仍是 `d694f89` 的 `reports/f26_acceptance_result.json`，当前 HEAD 没有用真实 key 重跑，`semantic_support` 是 not_judged，`cost_status` 是 unknown；`comparative_evidence` 是 not_run，F24 在 `fcceba5` 上有一次 probed 对照，`superior` 是 null；`f01.live_model`、`f04.live_model`、`f13.openhands_live_model` 是 not_run，`f09` 的 live 模型是 scripted_not_live，`f10.embedding` 是 not_filled；`f25.vulnerability_db` 是 offline_not_run。


## F26 正式验收重跑（head `27cfc9f`，PR #31）

2026-10-20 14:44（墨尔本时间，UTC 03:44），监督者在 `27cfc9fe0e2281941864120de9feea3409ceb19e` 上用真实 key 运行：

```sh
cd environments/openhands && uv sync --locked --no-build
cd ../ml && uv sync --frozen
docker pull python:3.12-alpine
cd ../..
export AETHER_LIVE_MODEL_BASE=https://api.deepseek.com/v1
export AETHER_LIVE_MODEL_ALIAS=deepseek-chat
# AETHER_LIVE_MODEL_KEY 只在进程环境里，不写入任何文件
uv run --locked --no-build python scripts/run_f26_acceptance.py --out reports/f26_acceptance_result.json
```

退出码 0，`status=probed`，`scripted_substitute=false`。协议、现场 BGE 混合检索、OpenHands 1.54.0 补丁（baseline 退出码 1，打补丁后 0）和 Linux 隔离四项都是 pass，`error` 为 null。3 次调用，合计 1137 token（输入 801，输出 336），上限是 8 次、20000 token。`cost_status` 是 unknown。比较报告 sha256 是 `ff2f43a69f1f2c81c5d21c128bcad4c7e53c36487352022fe021a9223a446649`，completion 263 token。`checker_sha256` 与 `snapshot_sha256` 和 `27cfc9f` 上现算的值一致。结果、日志和仓库 `reports/`、`secrets/` 的 key grep 计数为 0。

脚本原样生成的结果逐字节保存为 `reports/f26_acceptance_result_27cfc9f.json`，sha256 是 `68c5394a0331e4a389d3caef4544c00ddb8d11e657f03923d16b5c7658a3a428`。`reports/f26_acceptance_result.json` 保持 `d694f89` 的历史版本，`STATUS.json` 不改。

F26 输出路径（ADR-F50）：`scripts/run_f26_acceptance.py --out` 接受 `reports/f26_acceptance_result.json`，或者以当前 HEAD 前缀（7 到 40 位小写十六进制）命名的证据文件 `reports/f26_acceptance_result_<HEAD 前缀>.json`，例如在 `27cfc9f` 上跑就写 `--out reports/f26_acceptance_result_27cfc9f.json`，直接得到入库用的证据名，不必再手工改名，也不会覆盖 `reports/f26_acceptance_result.json` 的历史版本。别的 commit 前缀、嵌套目录、绝对路径和 `.verdict`/`.approval` 名字一律拒绝。验收结论写成同目录的 `f26_acceptance_result_<短 commit>.verdict.json`，所有者批准写成 `f26_acceptance_result_<短 commit>.approval.json`。证据白名单只有 `reports/f26_acceptance_result*.json` 和本文件；证据之后改了白名单以外的任何文件（包括 `STATUS.json`），`live_ready` 都回到 pending，需要在新 commit 上重跑。

`live_ready` 由所有者决定保持 pending。`acceptance_report` 的判定要求结果文件自身 `live_ready` 为 true（脚本不自证，永远写 false），并且结果的 `git_commit` 等于当前提交，这与所有者写回提交冲突。判定代码留到下一轮修。`semantic_support` 仍是 not_judged，`comparative_evidence` 仍是 not_run。

## R8-B 开源库替换（分支 `cursor/r8-b-open-source-replacements-68cf`）

基线已变基到 `origin/main` 的 `ab1ebef`。采集解析是已合并的 ADR-F41，威胁情报浏览器是已合并的 ADR-F43，本决定记为 ADR-F42。没有改 `contracts/`、`reference/`，没有把 `readiness.live_ready` 或 `f27.live_ready` 改成 passed。`f27.codegraph_enabled` 改为 true：锁文件 `product_enabled` 已是 true，`readiness.codegraph_enabled` 已是 passed，证据是 `reports/f15_product_result.json`。

编码作业：控制面不安装 OpenHands。四个包仍钉在 `environments/openhands` 的 1.54.0。沙箱标志仍由 `container_arguments` 手写：`--network none`、只读、丢掉全部 capabilities、用户 `65534:65534`。内存和 swap 上限改为 805306368 字节。一次入口采样的父进程 VmRSS 峰值是 283888 KiB，进程树是 306484 KiB，都超过原来的 256 MiB。`JOB_IMAGE` 仍是 Alpine digest。runner 使用在 `python@sha256:70729b46c69b4f1e97c4822c1af3df53a1476cf5ddc6c087c0c10bc3a5678c2f` 上构建的镜像。入口用 `openhands.sdk.Agent` 和 `Conversation`，工具是 `file_editor` 与 `terminal`（subprocess），由模型返回的编辑生成补丁，然后再用 `LocalWorkspace.execute_command` 跑测试协议。容器没有出网。模型请求只走挂载的 Unix socket。目录和套接字先收成属主权限（0700 / 0600），再用 POSIX ACL 把目录遍历和套接字读写交给 uid 65534；ACL 写不进去就拒绝启动，不退回 0777 或 0666。容器工作目录沿用镜像的 `/opt/openhands`，不再设到公开可写目录。宿主机代理核对作业令牌后调用 `ModelGateway.relay_chat`。每次调用新开一张 `coding_call` 子预留，并用编码作业自己的 fencing 和 operation 租约做一次一票：作业须处于 `STARTING`、`ACTIVE` 或 `EXPORTING`，令牌里的 `attempt_id` 等于 `fencing_token`，租约未到期。对不上是 `token_rejected`。已测 token 加在途上限再加 256 超过父预留是 `budget_exceeded`。这两类都在上游之前拒绝。子授权作废，会话令牌不作废。任务状态不读也不写。研究调用的 `_admit` 仍只接受 `RUNNING` 与 `VERIFYING`。结算优先用网关记下的 token。`/v1/chat/completions` 忽略请求体 timeout，超时固定 30 秒，只转发 `model`、`messages`、`tools`、`tool_choice`，`max_tokens` 由服务端写成 256。协议判定前用只读基线覆盖 `test_*.py` 并核对 sha256。供应商 key 只在网关进程，经 stdin 交接。没有上游时网关返回一次 finish，8 个输入 token 加 4 个输出 token，不改文件。有用量时按 token 数结算 micro-USD；没有用量（含已确认取消）`mark_unknown`。`_bounded_logs` 删除的 `assert process.stdout is not None and process.stderr is not None` 是旧 `Popen` 管道收窄；Docker SDK 的 `container_logs` 直接返回两段字节，空日志是 `b""`。`logs(follow=False)` 避免 docker-py 把 `follow` 默认成 `stream` 后取消作业卡住。证明：`test_entry_source_calls_the_agent_and_launch_keeps_other_images`、`test_agent_calls_the_model_socket_edits_the_file_and_strips_the_secret`、`test_a_finish_call_leaves_the_candidate_file_unchanged`、`test_rewritten_tests_cannot_pass`、`test_empty_upstream_returns_a_finish_call_with_token_usage`、`test_relay_posts_the_provider_key_and_ignores_http_proxy`、`test_relay_rejects_the_wrong_capability_alias_and_a_leaked_key`、`test_chat_body_keeps_only_the_allowlist_and_the_server_timeout`、`test_socket_proxy_checks_the_job_token_and_forwards_to_the_gateway`。重放和超预算的证明是 `test_replayed_ticket_and_over_budget_are_rejected_before_the_provider`，需要 Postgres，本机没有跑。容器、网关和预算扣减的证明是 `test_openhands_agent_edits_through_the_gateway_and_settles_tokens`，缺 Docker 时失败，不跳过。本机没有 Docker，这条集成测试没有跑。

技能评测：`Dataset.evaluate_sync` 调度用例，`grade` 仍写分。证明：`test_dataset_evaluate_sync_schedules_each_case`、`test_expired_deadline_raises_before_a_second_grade`。

请求体：Pydantic 模型保留原错误码。证明：`test_command_and_project_validation_call_pydantic`、`test_budget_bool_is_rejected_and_contract_bool_version_stays_an_int`、`test_patch_and_search_keep_only_supplied_fields`。

配置：pydantic-settings，布尔只认 `"1"`。凭证仍直接读环境变量。证明：`test_only_the_digit_one_enables_settings`、`test_bind_still_requires_the_digit_one`、`test_runtime_settings_keep_pause_and_provider_rules`。

密钥：detect-secrets 1.5.0，CI 增加 Gitleaks 8.30.1。证明：`test_trace_replaces_the_whole_secret_token`、`test_trace_tokens_and_builtin_aws_key_come_from_detect_secrets`。

容器和进程：docker 7.2.0 与 psutil 7.2.2。worker 仍是 `docker_forbidden`。`exec` 和 `kill` 走 Docker SDK。日志按流只保留尾部。`--rm` 的前台容器在超时后仍会删除。证明：`test_run_and_pull_use_the_sdk_and_not_subprocess`、`test_exec_kill_and_log_tail_use_the_sdk`、`test_recorded_role_reads_psutil_cmdline`。

安装：`environments/openhands` 使用 `uv sync --locked --no-build`。`func-timeout==4.3.5` 没有 wheel，锁文件指向仓库内由官方 sdist 构建、uv 记下哈希的 wheel。runner 在 Docker 可用且标签镜像不存在时构建；命令也写在 README。证明：`test_ci_workflow`、`test_runner_builds_the_openhands_image_when_docker_is_enabled`、`test_runner_stays_up_when_the_openhands_image_build_fails`。沙箱作业目录不再使用固定的公开路径，改由 `tempfile.mkdtemp` 创建。

2026-10-16 改为作业租约准入之后本地：冻结检查通过（`api_operations` 50），参考套件 76 OK（1.375s），单元 321 passed、1 warning（40.74s）。这次本地没有跑 Gitleaks。`test_replayed_ticket_and_over_budget_are_rejected_before_the_provider`、`test_coding_lease_does_not_rewrite_task_status` 和 `test_openhands_agent_edits_through_the_gateway_and_settles_tokens` 没有在本机跑。本机没有 Docker、Postgres 和 Temporal，web typecheck 和 doctor 没有在本机跑。`live_ready` 仍是 pending。`8d0bd11` 从 `WAITING_APPROVAL`、`DRAFT`、`NEEDS_REVIEW`、`FAILED`、`SUCCEEDED` 借用 `RUNNING` 的做法已撤掉。编码准入只看作业租约和 fencing，不改任务状态机。`9dbe90b` 的 CI 已通过：pack-and-unit、integration（385 passed，747.82s）、SonarCloud。pull request workflow `38969500944`，push workflow `38969494717`。SonarCloud：https://sonarcloud.io/dashboard?id=Jerry2003826_aether&pullRequest=31 。没有合并。

2026-10-16 修正真实 DeepSeek 编码中继。`99411ce` 在有 key 时公开编码作业停在 `held_micro_usd=8192`，作业却是 FINISHED，结果 `model_requests=0`。沙箱别名 `coder` 被原样发给 `deepseek-chat` 的上游；4xx 没有记状态，没有 usage 时预留保持 unknown，候选文件仍判完成。现在 `AETHER_LIVE_MODEL_ALIAS` 才是上游模型名，准入仍核对 `coder`。`stream=true` 时强制 `stream_options.include_usage=true`。JSON 和 SSE（含只在末块带 usage 的 DeepSeek 形状）都计量 `prompt_tokens`/`completion_tokens`。4xx/5xx 记下 `upstream_http_<status>`，不保存错误正文，作业不能 FINISHED。没有成功的模型调用（`model_requests<1` 且没有网关用量，或响应没有可用 usage）也不能 FINISHED。`edit_calls>0` 的补丁来自 Agent，事件 `patch_source` 为 `agent_edit`，否则是 `candidate_files`。没有上游时脚本化 finish 仍是 8/4，候选文件仍可决定通过。日志不含密钥和正文。本地：冻结检查通过（`api_operations` 50），参考套件 76 OK（1.408s），单元 327 passed、1 warning（46.06s）。本机没有 Docker、Postgres 和 Temporal，integration 没有跑。这次提交的 CI 还没有记入。`live_ready` 仍是 pending。没有合并。

2026-10-16 再变基到 `origin/main` 的 `ab1ebef`（PR #29，ADR-F43）。ADR-F42 没有改号。`playwright` 改为 `==1.64.0`，pydantic-evals、pydantic-settings、detect-secrets、docker、psutil 仍在控制面依赖里。威胁情报浏览器的 SOCKS 绑定、审计和默认关闭没有撤掉。编码准入仍不改任务状态。这次变基后本地：冻结检查通过（`api_operations` 50），参考套件 76 OK（1.299s），单元 360 passed、1 warning（44.23s）。本机没有 Docker、Postgres 和 Temporal，integration 没有跑。`72af935` 的 pack-and-unit 失败：Gitleaks 把 Tor 官方签名指纹 `A3C4F0F979CAA22CDBA8F512EE8CBC9E886DDD89` 当成 generic-api-key，出现在 `config/threat_browser.yaml`、`infra/images.lock.json` 和 `services/worker/aether_worker/threat_pins.py`。这是公开指纹，不是密钥。`.gitleaks.toml` 只放行这一串。`310eddc` 的 CI 已绿：pack-and-unit、integration（397 passed）、SonarCloud。

2026-10-16 修正 `310eddc` 的真实 DeepSeek 预留。两次调用约 2751/75 与 2875/168 之后，4096 的父预留拒绝第三次调用；空白报告让 `model_requests=0`、`edit_calls=0`，作业仍 FINISHED，父预留 `unknown`，held 4096、spent 0。现在单轮预留默认 4096 token（`AETHER_CODING_CALL_RESERVE_TOKENS`，金额未设时与 token 相同），不够时在任务非验收上限内按次追加。实测量超过预留时 `settle_measured` 按实际 token 结成 `known` 并释放冻结，超支记 `book_result=overrun`。没有用量仍 `mark_unknown`。发布的 `model_requests` 取网关成功的 `coding_call` 行数。`agent_completed` 不是 true，或父预留有 `admission_error`，作业是 FAILED，即使磁盘上的测试已经通过。脚本化 finish 仍不编辑：损坏候选是 FAILED，候选已经返回 42 时是 FINISHED。`test_openhands_agent_gateway.py` 会清掉 `AETHER_LIVE_MODEL_ALIAS` 以及相关外部变量。大用量证明是 `test_large_token_rounds_extend_the_reservation_and_settle_actual_usage`（每轮约 3000 输入，view、编辑、finish）。本地：冻结检查通过（`api_operations` 50），参考套件 76 OK（1.290s），单元 361 passed、1 warning（42.67s）。本机没有 Docker、Postgres 和 Temporal，integration 没有跑。这次提交的 CI 还没有记入。`live_ready` 仍是 pending。没有合并。

## R8-A 审查收紧（同一分支，ADR-F41 未新开编号）

`b40ce32` 的 CI 已绿：`pack-and-unit`、`integration`、SonarCloud（workflow `38937123243` 与 `38937117126`）。随后按 PR #30 的 Codex P1 收紧，没有改 `contracts/`、`reference/`，没有把 `readiness.live_ready` 改成 passed，没有合并 PR。

- 非法 YAML 的 markdown frontmatter 变成 `IngestError("parse_rejected")`。证明：`test_invalid_markdown_yaml_is_parse_rejected`。
- Retry-After 的 NaN、无穷不是有限数，改走指数退避。证明：`test_retry_after_rejects_non_finite_values`。
- ACTIVE 索引的行和 manifest 必须等于当前 `TOKENIZER_VERSION`，否则 `tokenizer_mismatch`，且发生在读缓存和 BM25 之前。search 不重建。证明：`test_require_tokenizer_version_rejects_the_previous_cut`、`test_active_generation_with_old_tokenizer_is_refused_before_cache`、`test_active_manifest_with_old_tokenizer_is_refused_before_bm25`。
- 重定向链共用一次 tenacity 预算。两跳之后传输失败，起点、中跳和失败目标各 3 次，不是 27 次。证明：`test_redirect_chain_shares_one_retry_budget`。`test_ssrf_does_not_connect_to_loopback_or_follow_redirect` 仍要求重定向前 opener 只调用 1 次。
- RSS 先按 UTF-8、UTF-16（含 BOM、UTF-16LE 声明、UTF-16BE BOM）和 UTF-32 解码，再拒绝 `<!DOCTYPE` / `<!ENTITY`，并且在 `feedparser.parse` 之前。证明：`test_utf16_entity_declarations_are_rejected_before_feedparser`。`test_rss_parser_is_isolated_and_rejects_entities` 仍要求 UTF-8 billion laughs 为 `parse_rejected`。
- 网页跳过 BOM、XML 声明和已闭合注释后再交给 trafilatura。未闭合注释仍是纯文本。证明：`test_html_preamble_still_uses_trafilatura`。
- 技能 metadata 只读到第二个 `---`。证明：`test_metadata_reads_only_the_frontmatter_fence`。

本机没有 PostgreSQL、Temporal 和 Docker。全套集成测试没有在本机跑。这次本地：`verify_freeze` 通过（`api_operations` 50），参考套件 76 OK，`pytest tests/unit` 297 passed。

提交 `d215ebc` 的 CI 已通过：`pack-and-unit`、`integration`、SonarCloud。workflow：

- https://github.com/Jerry2003826/aether/actions/runs/38939914317
- https://github.com/Jerry2003826/aether/actions/runs/38939904243

质量门通过，Sonar 仍报 4 个新 issue，没有挡住合并检查。用 `@codex review` 请求复审时，连接器回复需要 Codex 账号连接 GitHub，没有产生针对 `d215ebc` 的新审查。上一次 Codex 审查仍停在 `716af7c`，摘要里的 findings 仍是 unresolved。其中 frontmatter、Retry-After、HTML 注释、技能正文和 RSS 编码五条评论在新 diff 上已过期；分词版本和重试装饰器两条仍锚在未改动的行上，对应行为已分别改到 `retrieval.py` 和 `_fetch_once`。`live_ready` 仍是 pending。

## R8-A 采集解析换成固定版本的开源库（分支 `cursor/r8-a-ingest-libraries-47e9`）

基线是 `origin/main` 的 `a2b9313`。ADR-F40 仍是已合并的最后一条，本决定记为 ADR-F41。没有改 `contracts/`、`reference/`，没有把 `readiness.live_ready` 改成 passed。SSRF、钉住 IP、产物账本、outbox、幂等和 fencing 仍是手写。

替换：feedparser 6.0.14、trafilatura 2.3.1、docling-slim 2.140.0（`format-pdf` 与 `format-office`，不用完整 docling）、jieba 0.42.1、python-frontmatter 1.3.0、httpx（采集传输原本已是 httpx）、langchain-text-splitters 1.1.3 的 `CharacterTextSplitter`、tenacity 9.2.1。jieba 只有 sdist，wheel 在 `third_party/wheels/jieba-0.42.1-py3-none-any.whl`。`CHUNKER_VERSION` 仍是 `codepoint-1`，`PARSER_VERSION` 仍是 `text-1`。`TOKENIZER_VERSION` 改为 `jieba-0.42.1-cut+code-symbols`。

本机没有 PostgreSQL、Temporal 和 Docker。`tests/integration` 全套没有在本机跑。`test_fixture_download_is_real_and_parser_stays_static` 因没有数据库被 skip。直接对本地 `/slow` 调用 `fetch_url`：`ReadTimeout`，3 次尝试，15.65 秒。抓取失败集成测试的等待改为 45 秒，断言仍是 `FAILED` 与 `fetch_failed`。

PR https://github.com/Jerry2003826/aether/pull/30 的 CI 已通过：`pack-and-unit`、`integration`、SonarCloud。两次 workflow 都是 success：

- https://github.com/Jerry2003826/aether/actions/runs/38934988113
- https://github.com/Jerry2003826/aether/actions/runs/38935020559
- SonarCloud：https://sonarcloud.io/dashboard?id=Jerry2003826_aether&pullRequest=30

`live_ready` 仍是 pending。

```text
uv lock
uv sync --locked --no-build
uv run --locked --no-build python scripts/rebuild_spec.py
uv run --locked --no-build python scripts/verify_freeze.py
# exit 0，api_operations 50
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'
# Ran 76 tests in 0.797s, OK
uv run --locked --no-build pytest -q tests/unit tests/integration/test_ingest.py
# 294 passed，1 skipped，1 failed
# skipped: test_fixture_download_is_real_and_parser_stays_static（没有 AETHER_ADMIN_DATABASE_URL）
# failed: test_playwright_profile_renders_javascript（当时没有 Chromium）
uv run --locked --no-build playwright install chromium
uv run --locked --no-build pytest -q tests/integration/test_ingest.py::test_playwright_profile_renders_javascript tests/integration/test_ingest.py::test_rss_parser_is_isolated_and_rejects_entities tests/integration/test_ingest.py::test_offsets_cover_cjk_emoji_and_newlines tests/unit/test_r8a_libraries.py
# 13 passed
```

## R7 凭证分离、镜像摘要、产物恢复与崩溃演练（分支 `cursor/r7-cred-sandbox-recover-0956`）

基线已变基到 `origin/main` 的 `b75fb36`（PR #25 已合入）。ADR-F34 是公开采集，ADR-F35 是复核出口，ADR-F36、ADR-F37、ADR-F38 是编码作业、取消回收和审查收紧，ADR-F39 是采集域名、抓取终态和跟踪批准。本路凭证、镜像、产物和崩溃演练改记 ADR-F40。没有改 `contracts/`、`reference/`，没有改 F26 结果文件字节，没有把 `readiness.live_ready` 改成 passed。`f26.live_ready` 仍是 false。`service.py` 同时保留 `dispatch_approved_tools`、`execute_queued_coding_jobs`、`execute_queued_ingestions` 和 `launch_privileged_roles`。`goal_effect.py` 同时保留所有者批准和凭证拆分。编码作业的 `JOB_IMAGE` 改为与沙箱相同的 digest，取代 ADR-F36 正文里的 `python:3.12-alpine`。显式传入 `python:3.12-alpine` 的编码测试参数没有改。

凭证：`python -m aether_worker` 把验收库地址经 stdin 交给 `aether_worker.verifier_process`，把供应商 key 交给 `aether_gateway`，把 Docker 探测交给 `aether_worker.runner_process`，然后从环境删除 `AETHER_VERIFIER_DATABASE_URL` 与 `AETHER_LIVE_MODEL_KEY` 并 `execve` 重新执行。`/proc/pid/environ` 只记录启动环境，只弹出变量不够。进程内测试仍可构造带 `verifier_url` 和 `live_model_key` 的 `WorkerEndpoints`。

镜像：沙箱、隔离和 F26 校验都引用 `python@sha256:1b668429b3511ab407d8e00648891631b0b1a4d7e15e3ca70f38ab5b91ad4ab4`。评分镜像用 `--require-hashes` 安装 `pytest==8.3.5`，运行时用构建出的镜像 id。

产物：`serve` 在 `aether-worker-ready` 之前对 `projects.json` 调用 `ArtifactStore.recover`。`get` 循环读到账本长度加一字节。

Docker：`docker info --format {{.ServerVersion}}` 非空才是 `enabled`，否则 `unsupported`。worker 角色不调用 daemon。编码沙箱的 docker 动作由 runner 进程执行。技能评分在验收进程执行，版本状态仍由 worker 写回。`CodingJobResult.status` 仍是 `ACTIVE`。

崩溃演练：`scripts/run_crash_recovery_drill.py` 只接受 `aether-drill-` 加 8 位小写十六进制的容器。备份时先停容器，再一起复制 Postgres 与演练 sqlite，然后才启动。删除该 sqlite 前，路径必须解析到 `aether-drill-` 加 8 位十六进制目录。确认值不是 `restore-aether` 或哈希不符时，不停止容器也不删 sqlite。`SUCCEEDED` 只和 `COMPLETED` 对齐；冲突的终态记 `diverged` / `human_review`，`rewritten` 为 false。不改写终态，不回退 Temporal。容器以宿主机 uid 运行，并设置 `USER=temporal` 与 `HOME=/state`，因为镜像 passwd 没有 CI runner 的 uid 时，进程会在打开 sqlite 之前退出。端口可连之后再等 0.4 秒，容器仍在运行且端口仍可连才算就绪。路径只接受当前工作目录。工作流编号只接受字母、数字、点、下划线和连字符。

审查修复：终态必须成对才算 aligned。Postgres 与 sqlite 都在容器停止期间复制。删除前解析演练目录。恢复前校验确认和哈希。worker 读 `goal_effect.ENDPOINTS`。覆盖 `role-pids.json` 前结束上一组角色进程，且只结束命令行仍是验收、网关或 runner 的进程。回环 HTTP 使用空 `ProxyHandler`，不跟随 `HTTP_PROXY`。角色监听用 `handle_request` 轮询，不调用 `http.server`，也不调用 `serve_forever`。runner 的健康检查使用启动时的探测结果。

变基到 `b75fb36` 之后，2026-10-16 本地：冻结检查通过（`api_operations` 50），参考套件 76 OK，单元 277 passed（105.49s），集成 382 passed、1 warning（547.92s，含崩溃演练、凭证分离、编码技能终态和 ADR-F39 采集测试），web typecheck 在 Node 22.14.0 上退出码 0（CI 使用 Node 24），doctor `--require-services` 退出码 0。`reports/doctor.json` 没有提交。`live_ready` 仍是 pending。这次提交的 CI 还没有记入。

## SYS-01 后续：PR #23 的八条 Codex 意见（分支 `cursor/r6-entry-followup-168c`）

基线改为 `cfbc65d`（PR #24、PR #28 与 PR #26 已合入 main）。ADR-F34 留给 GitHub/arXiv 采集、工具账本、来源删除缓存和只读推荐。ADR-F35 留给任务流程复核。ADR-F36、ADR-F37 与 ADR-F38 留给编码作业和技能评测。八条意见里仍属于本决定的部分改记为 ADR-F39。域名白名单同时覆盖 `url`、`rss`、`github_api` 和 `arxiv_api`。GitHub 与 arXiv 的官方主机、夹具主机和不跟随重定向都保留；非官方主机仍是 `source_host_rejected`。复核出口、所有者 `approve_goal`、活动时间、continue-as-new、投递租约、幂等冲突和 `evidence_retained` 都保留。编码作业和技能评测仍按 ADR-F36 至 ADR-F38 跑到可查询终态；本决定不改这两条入口的合同和路由。没有改 `contracts/`、`reference/`，没有删断言，也没有把仍成立的断言放宽。`live_ready` 没有改。没有改 `STATUS.json`。

证明用例：

- 域名与重定向：`test_url_allowlist_and_redirects`。其中包含官方主机和已放行夹具主机上的 `github_api` / `arxiv_api`，未批准时是 `domain_rejected`。
- 已批准夹具域名上的真实抓取：`test_github_and_arxiv_are_fetched_indexed_and_searchable` 仍要求两条采集 SUCCEEDED，并在请求里写上 `127.0.0.1`。
- 连接前拒绝：`test_approved_domain_is_required_before_github_or_arxiv_connects`。夹具服务收到的请求数是 0。
- 本地产物：`test_local_document_indexes_the_uploaded_artifact`。locator 仍是本项目产物 id。
- 抓取失败：`test_fetch_failures_reach_a_terminal_state`。
- 缺失引用：随机任务、产物和技能版本是 404 `not_found`，不写编码作业或评测行。合同仍要求 202、Idempotency-Key 和 CSRF。文档是 `test_skill_evaluate_cannot_be_scored_by_the_actor`。
- 暂停与批准人：`test_activated_watch_records_the_approver_and_can_pause`。
- 无批准人的执行：`test_runner_refuses_an_active_watch_without_an_approver`。
- 词法检索：`test_lexical_search_ignores_a_missing_embedding_process`。
- 来源过滤：`test_source_filter_keeps_chunks_outside_the_global_window`。

Codex 的三条 P2 已接上，断言没有放宽，`live_ready` 没有改。`evaluateSkill` 与 `createCodingJob` 不再按 422 `unsupported` 验收：PR #26 的 ADR-F36 至 ADR-F38 要求它们跑到可查询终态。本决定把这两条入口的断言改成缺失引用返回 404 `not_found`、评测列表为空、编码作业和评测行数为 0，合同仍要求 202、必填 Idempotency-Key 和 CSRF。PR #26 里要求终态、取消确认和租约的断言没有放宽。

- 文本 PDF 按媒体类型抽出 `Tj`/`TJ`/`'` 的正文再索引，原始字节仍按 `application/pdf` 保存。ZIP 等其他媒体是 `parse_rejected`。证明：`test_text_pdf_is_indexed_as_extracted_text`、`test_text_pdf_extracts_shown_text_and_ignores_the_container`。
- 已暂停或已删除的跟踪在确认 schedule 不存在后，于当时的 `version` 写入 `schedule_removed`。worker 循环跳过这些行，不再每 250ms `describe`。从 ACTIVE 暂停或再次激活时清掉标记。证明：`test_stopped_schedule_is_reconciled_once`。
- 非空 `source_ids` 只给允许的 chunk 位置累加 BM25 分，不再向检索器请求整库的 k。证明：`test_filtered_lexical_does_not_rank_the_whole_corpus`。`test_source_filter_keeps_chunks_outside_the_global_window` 仍要求被全局窗口截掉的片段能在过滤后出现。

变基到 `cfbc65d` 之后的本机回归（PostgreSQL 17.11 pgvector 0.8.7，Temporal 1.9.1，Docker 29.1.3，Hermes v0.22.1）：

```text
uv run --locked --no-build python scripts/verify_freeze.py
# exit 0，api_operations 50
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'
# Ran 76 tests in 2.038s, OK
uv run --locked --no-build pytest -q tests/unit
# 251 passed in 106.41s
PATH="$HOME/.local/bin:/workspace/.hermes/.venv/bin:$PATH" \
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 \
  uv run --locked --no-build pytest -q tests/integration
# 第一次：376 passed，1 failed，1 warning，511.02s
# 失败是 test_pinned_hermes_identity_and_local_protocol，identity commit 为 None
# 单独重跑该测试：1 passed in 12.09s
# 全量重跑：377 passed，1 warning，485.03s
# 没有 skip，没有 xfail
(cd apps/web && pnpm typecheck)
# exit 0（本机 Node 22.14.0；CI 使用 Node 24）
```

`reports/doctor.json` 的本机探测差异没有提交。

变基前的头 `517cd74` 上，`pack-and-unit`、`integration` 与 SonarCloud 质量门曾通过。Cursor Security Reviewer 没有安全发现。Approval Agent 判定高风险、需要人工评审，没有代码级 P0/P1。PR #23 的八条线程已回复并附上该提交。那一轮 CI 不覆盖 `cfbc65d` 上的这次变基。

头 `3a28a5f` 上的 CI 已通过。两次 workflow 都是 success：

- https://github.com/Jerry2003826/aether/actions/runs/38914706599 ：`pack-and-unit` 46s，`integration` 10m29s
- https://github.com/Jerry2003826/aether/actions/runs/38914697785 ：`pack-and-unit` 50s，`integration` 12m9s
- SonarCloud Code Analysis 通过：https://sonarcloud.io/dashboard?id=Jerry2003826_aether&pullRequest=25

这条交接提交在 `3a28a5f` 之后。它自己的 CI 通过之前，不把新 head 记成通过。PR https://github.com/Jerry2003826/aether/pull/25 保持 ready，不合并。所有者在当前 head 重跑 live F26 之前，`live_ready` 保持 pending。

## R7-1 编码作业与技能评测（分支 `cursor/r7-coding-jobs-skill-eval-84e7`）

基线已变基到 `origin/main` 的 `5fa78f7`（PR #28 已合入）。ADR-F34 是公开采集，ADR-F35 是复核出口。本路编码作业和 `skill.evaluate` 改记 ADR-F36。没有改 `contracts/`、`reference/`。`readiness.live_ready` 仍是 `pending`。

ADR-F33 里这两条入口的 422 `unsupported` 由 ADR-F36 接替。Watch 循环仍按 ADR-F33。GitHub 与 arXiv 采集、工具账本和检索可见性按已合入的 ADR-F34。复核出口、所有者批准、活动时间和投递租约按已合入的 ADR-F35，本路不改那些行为。`route_pending` 在采集之后先派发已批准工具，再跑编码作业和技能评测。成功的编码状态是冻结检查约束里的 `FINISHED`，没有 `SUCCEEDED`。

编码作业：`POST /v1/projects/{id}/coding-jobs` 在任务或基线产物不存在时返回 404 `not_found`，不写 outbox。合法请求 202。worker 消费 `coding.create`，在 `python:3.12-alpine` 里跑所有者放进基线产物的候选和测试。镜像现由 ADR-F40 的 `JOB_IMAGE` digest 取代这一句里的可变标签。容器断网、只读、丢掉全部 capability、`no-new-privileges`、pid 上限 64、内存和 swap 各 256MiB、1 CPU、`/tmp` 为 tmpfs、用户 65534。不挂 Docker socket，不继承 worker 环境。测试通过且网络探测不是 0、环境里没有凭证名时是 `FINISHED`，否则 `FAILED`。失败后同一任务和作业键再提交走 `coding.retry`，fencing 加一，新建 operation 和 capability。还没失败是 409 `job_not_retryable`。每次尝试在现有账本预留 1 micro-USD 和 1 token，沙箱结束后按实际 0 结算；预留之后进程失败则 `mark_unknown`，未决账单继续占用。补丁、测试结果和事件挂到任务产物。公开合同没有单独的编码作业查询。这次不启动 OpenHands，也不发作业范围的模型调用。

取消和 TTL 见 ADR-F37。任务 `cancel` 把 `resume_state` 写成 `cancel_requested`。作业轮询到这个状态，或任务已是 `CANCELLED`，就先留下限长日志，再用 10 秒 grace 停掉带 `aether.coding=<job id>` 标签的容器，第二次列表为空才写成 `CANCELLED`。事件里 `cancel_state` 是 `confirmed`，`external_effect` 仍是 `unknown`。capability 撤销，该次预留按实际 0 结算。容器还在就不进入终态，租约清掉，已预留账单 `mark_unknown`。租约在 `operations.lease_until`，领取和轮询各续 30 秒。截止时间已到且租约过期才回收；抢不到租约不调用 docker，也不删除作业行。确认停掉后截止时间到达是 `FAILED` / `deadline_exceeded`。`CANCELLED` 不能用同一作业键重试。ADR-F26 的 `LinuxRunner.cancel` 没有改。

技能评测：合法 `skill.evaluate` 返回 202，不插入不能更新的 `QUEUED` 行。`evaluation.create` 仍只插入没有分数的 `QUEUED`。verifier 按数据集清单用 SYS-02 隔离评分器逐项评分，`record_evaluation` 写不可变评测和报告。指标沿用 SYS-07。`baseline_cost` 为 0 且 `candidate_cost` 不为 0 时，在启动容器前记 `REJECTED`，`metrics` 为 NULL，`error_code` 为 `non_finite`。一个 family 是 `INSUFFICIENT_EVIDENCE`，版本变为 `EVALUATING`，不晋升。development 遇到 holdout 是 `dataset_isolated`。终态用 `GET /v1/projects/{id}/evaluations` 查询。`apply_verdict` 同时更新状态列和 `manifest.status`，但不覆盖已经是 `CANARY` 或 `ACTIVE` 的版本。

审查收紧见 ADR-F38。过期的编码尝试不能靠旧的 fencing 或 operation 改写重试后的行。同一作业键在受理事务里串行，已有未消费命令时再次 202 返回同一个资源。沙箱日志只留尾部。未等待的 `async def test_*` 记失败。请求若带 `budget.active_seconds`，整次评测到点就停掉评分容器并记 `deadline_exceeded`；没有这个字段不加期限。`baseline_version_id` 必须属于同一技能，否则 404 且不写 outbox，合法基线写入评测行。`security_failure` 先于样本量门槛。终态追加任务事件 `coding_job.terminal`，代码页用现有事件流查看并保留作业编号。没有新增合同路由。

有意改写的断言：

- `tests/unit/test_api_ui_doc.py` 的 `test_coding_jobs_reach_a_sandbox_terminal_state`：编码说明从 unsupported 改为 202、FINISHED、FAILED。
- `tests/integration/test_console_records.py` 的 `test_console_coding_job_matches_the_database`：真实工作区从 422 `unsupported`、零行改为 202 后 `FINISHED`，命令 `DELIVERED`，补丁含 `return 42`。目标文本仍不回显。
- `tests/integration/test_console_api.py` 的 `test_skill_import_does_not_score_or_execute`：自带 `score` 仍是 422。合法评测从 422 `unsupported`、评测列表为空改为 202，随后 `REJECTED` 且 `metrics` 为 NULL，正文没有 Infinity 或 NaN。部署计数仍是 0，版本仍是 `QUARANTINED`。同文件里推荐 GET 不写曝光仍按 ADR-F34。
- `tests/integration/test_sys01_entry.py` 的 `_assert_missing_jobs_are_not_queued`：随机任务、产物、技能 id 从 422 `unsupported` 改为 404 `not_found`。编码作业和评测行数仍是 0。
- `tests/integration/test_console_browser.py` 的 `test_console_shows_real_states_and_does_not_execute_html`：页面文案改为终态说明。登录后的代码页提交真实作业，状态是「作业已排队，还没有通过结果。」刷新会轮换 CSRF，所以提交前重新读取会话。未登录的窄屏仍是「还没有登录。」

新增测试：`tests/unit/test_coding_job_lease.py` 的 `test_stop_uses_a_ten_second_grace_and_checks_the_job_label`、`test_live_lease_blocks_reap_and_unconfirmed_stop_is_not_terminal`；`tests/integration/test_r7_coding_cancel.py` 的 `test_cancel_is_cancelled_only_after_the_container_is_gone`、`test_reaper_does_not_remove_a_leased_job`。审查跟进：`tests/unit/test_review_bounds.py` 的 `test_log_tail_keeps_only_the_requested_bytes`、`test_zero_active_seconds_is_already_due`、`test_missing_active_seconds_sets_no_deadline`、`test_grader_timeout_removes_the_named_container`、`test_negative_active_seconds_is_a_deadline_error`；`tests/unit/test_coding_skill_pipeline.py` 的 `test_lone_surrogate_is_rejected_as_an_invalid_bundle`；`tests/unit/test_skill_judge_metrics.py` 的 `test_threshold_failures_stay_ineligible` 增加「一个 family 且 `security_failure` 为真是 `REJECTED`」，原有门槛断言仍在；`tests/integration/test_r7_review_followups.py` 的 `test_duplicate_job_key_is_one_accepted_command`、`test_unrelated_baseline_is_not_accepted`、`test_active_seconds_zero_rejects_before_a_grade`、`test_canary_and_baseline_survive_evaluation`、`test_slow_grader_stops_when_active_seconds_expire`、`test_async_failure_is_visible_on_the_task_stream`、`test_stale_attempt_cannot_overwrite_a_requeued_job`。这些测试先失败，补上实现后通过。没有 skip 或 xfail，没有改 `contracts/` 或 `reference/`。

变基到 `5fa78f7` 之后的本机回归（PostgreSQL 17.11 pgvector 0.8.7，Temporal 1.9.1，Docker 可用，Python 3.13.16）：

```text
uv run --locked --no-build python scripts/verify_freeze.py
# exit 0，api_operations 50
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'
# Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit
# 244 passed in 104.54s
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 \
  PATH="$HOME/.local/bin:.hermes/.venv/bin:$PATH" uv run --locked --no-build pytest -q tests/integration
# 368 passed, 1 warning in 360.79s
(cd apps/web && pnpm typecheck)
# exit 0（本机 Node 22.14.0；CI 使用 Node 24）
```

这次变基后没有重跑 `doctor --require-services`。`reports/doctor.json` 没有提交。

做不到：沙箱里没有 OpenHands，也没有作业范围的模型网关。没有新增编码作业 GET。持有 worker 数据库口令的人仍可以伪造账本。`live_ready` 仍要所有者重跑 live F26。

八条 Codex P1 已在实现里：终态写入核对 fencing 与 operation；`active_seconds` 只在请求带了该字段时限时并停掉具名评分容器；基线必须属于同一技能并写入评测行；`CANARY` 与 `ACTIVE` 不被覆盖；孤立代理字符是 `bundle_invalid`；沙箱日志只留尾部；终态走现有 `coding_job.terminal`，页面保留作业编号；未等待的 async 测试记失败。容器名断言是期望的稳定名称，不再和自身比较。

下一步：同一 PR 保持 ready，不合并。等变基后的 CI（pack-and-unit、integration、SonarCloud）全绿。若失败或出现新的审查意见，修到全绿再收口。

## P2-09 复核出口、所有者批准、活动时间与工作流投递（分支 `cursor/r7-workflow-review-budget-f3e3`）

基线已变基到 `6f223f7`（PR #24 已合入，ADR-F34 归公开采集）。本决定记为 ADR-F35。没有改 `contracts/`、`reference/`。没有把 `live_ready` 改成 passed。没有新增 OpenAPI 操作，公开命令仍是 approve_goal、pause、resume、cancel。编码作业、技能评测、采集/MCP/检索、安全隔离和备份产品代码没有改。没有低风险自动批准：仓库里没有预批准模板登记。

- NEEDS_REVIEW 记下原阶段。所有者用现有审批接口批准后回到 QUEUED、RUNNING 或 VERIFYING；拒绝则取消并撤销未发出的预留。`budget_unreconciled` 批准时确认账单，拒绝时释放冻结。内部 outbox kind 是 `resolve_review`，不是公开命令。
- worker 不再把 start 命令的 owner_id 写成 `goal_contracts.approved_by`。执行前必须有所有者的 `approve_goal`。`scripts/run_live_task_check.py` 在看到合同哈希后显式提交批准。
- active elapsed 只累计 RUNNING 与 VERIFYING。排队、审批、暂停和复核不计入。已开始的调用在 worker 离线时继续计时。continue-as-new 不重置这笔账。ADR-F21 的墙钟那一句保留，并注明由 ADR-F35 取代。
- 终态结束本次 workflow run，并在历史达到 5000 或服务端建议时 continue-as-new。工作流 ID 复用改为 `REJECT_DUPLICATE`。已结束的 run 不再启动成新 run。投递器领取时写租约，退避 1、2、4…秒，上限 60 秒，最多 8 次。
- 审批决定失败后，幂等键写成真实的 409，不再停在 `response_status=0`。同一键、同一载荷可以继续；不同载荷仍是冲突。超额账单可以确认或释放，且不能改成相反决定。
- 已成功任务的答案和验收报告拒绝删除，HTTP 409 `evidence_retained`。任务保持 SUCCEEDED。`project_private` 上传仍可删除。

有意改动的既有断言和准备步骤：

- `answered_task(delete_answer=True)` 期望从 204 改为 409 `evidence_retained`，任务仍是 SUCCEEDED。
- `test_audit_round3` 去掉 delete_answer 参数，新增 `test_round3_succeeded_answer_deletion_is_refused`；corrupt_answer 与 delete_source 仍要求 verdict 不是 PASS。
- 截止时间断言仍在，计时起点从 `tasks.created_at` 改为未闭合的 `task.active` start（round4 剩余时间为 0、round5 验证重试与终态提交、live 墙钟路径）。
- 需要执行过 WAITING_APPROVAL 的用例插入真实 `approve_goal`（`tests/integration/goal_approval.py` 或 HTTP）。成功断言没有放宽。
- 创建合同的 `_ensure_contract` 调用传入 `approved_by`（r6 草案不符、round3 错误事实）。
- 顺序测试在第二次投递前把租约过期；送达顺序仍是 start、pause、resume。
- 终态会自己结束 workflow，`_stop_workflow` 接住已经完成时的 `RPCError`。状态和尝试次数断言不变。
- `_FlakyHandle` 增加 `describe()`，取消后重试的断言不变。

本机回归（PostgreSQL 17.11 pgvector 0.8.7，Temporal CLI 1.5.1 开发服务器 1.29.1；本机没有 Docker、Playwright Chromium、Hermes）：

```text
uv run --locked --no-build python scripts/verify_freeze.py
# exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'
# Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit
# 231 passed in 16.99s
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 \
  uv run --locked --no-build pytest -q tests/integration
# 320 passed, 38 failed, 1 warning in 250.78s
# 38 条都是环境：docker 不存在、Playwright Chromium 缺失、hermes_cli_missing
# 没有 skip，没有 xfail
```

本路定向：`tests/integration/test_r7_review_budget.py` 加上顺序、重试和两条投递器用例 16 passed。worker 进程、p0 批准和历史回放 13 passed。

剩余边界：没有预批准模板，低风险自动批准未实现。已被终止且任务尚未终态的 workflow 不会被重新启动。本机 Temporal 是 1.29.1，CI 镜像是 1.9.1；回放在本机通过，以 CI 为准。`live_ready` 仍是 pending。

提交 `771499e`。PR #28 已标为 ready：https://github.com/Jerry2003826/aether/pull/28

CI 在 `771499e` 上全绿：

- pack-and-unit：run 38900608296（48s）、run 38900641351（46s）
- integration：run 38900608296（7m46s）、run 38900641351（8m36s）
- SonarCloud Code Analysis：PR #28，pass

`live_ready` 仍是 pending。低风险自动批准未实现。已被终止且任务尚未终态的 workflow 不会被重新启动。

## P2-09 公开采集、工具账本、检索可见性与只读推荐（分支 `cursor/r7-ingest-tools-search-4ea5`）

基线 `cc471e3`（PR #20/#21/#22/#23 已合入，ADR 用到 F33）。本路只做四项。没有改 `contracts/`、`reference/`、`STATUS.json`。没有把 `live_ready` 改成 passed。没有新增 OpenAPI 操作。编码作业、技能评测、目标工作流和安全隔离没有改。决定见 ADR-F34。

- `github_api` 与 `arxiv_api` 由 worker 经钉住地址的 HTTP 客户端抓取。GitHub 只连 `api.github.com`（夹具主机要同时打开 `AETHER_INGEST_ALLOW_FIXTURES=1` 和 `AETHER_INGEST_FIXTURE_HOSTS`）。仓库根改写为 `/readme`，只解码内联 base64，不跟随 `download_url` 或重定向。arXiv 编号展开到 `export.arxiv.org/api/query`，Atom 在原有隔离进程里取 title、summary、author。正文走既有切块、嵌入和索引，`POST /search` 能检索。
- `route_pending` 在采集之后调用 `dispatch_approved_tools`。只使用已审核 manifest 的 `argv` 与 `bindings`。风险和幂等以注册表为准。授权必须事先存在。MCP 未知结果记 UNKNOWN；幂等工具用新进程对账一次，`non_idempotent` 不重试。`_mark_task` 不改写 SUCCEEDED、FAILED、CANCELLED。
- 成功的 `source.delete`（恰好更新一行）给该来源的 chunk 打 tombstone，并只递增 `visibility_epoch`、丢掉该项目的检索缓存。不调用 `invalidate_derived`。重放删除不再递增。
- `GET /recommendations` 只读预览，不插入画像或曝光。没有画像时 `profile_version` 为 0，`impression_id` 为 null。这与 OpenAPI 里 impression_id 必填 UUID 不一致，合同未改，偏差记在 ADR-F34。`rank_candidates` 仍是显式写入。

有意改动的既有断言：`tests/integration/test_console_api.py` 的 `test_recommendations_feedback_and_costs_read_the_ledger`。GET 不再要求写出曝光行，反馈请求不再带 `impression_id`。标题、exploration 为 false、policy_version、反馈条数和检索 503 仍在。去掉的是对曝光行 `collaborative_filtering` 的读取。

本机回归（PostgreSQL 17.11 pgvector 0.8.7，Temporal 1.9.1，Docker 29.1.3，Hermes v0.22.1）：冻结检查通过，参考套件 76，单元 231。集成在 Hermes 不在 PATH 时 347 passed、1 failed（`test_pinned_hermes_cli_prints_its_real_version`）。把 `.hermes/.venv/bin` 放入 PATH 后该探针与本路用例通过。doctor exit 0。PR #24 已合入 `6f223f7`。

## SYS-08 验收报告与 SYS-03 快照边界（分支 `cursor/r6-report-sys08-sys03-e789`）

基线已变基到 `76fd71c`（PR #22，ADR-F31 归 SYS-06/04）。本分支只关闭 SYS-08 与 SYS-03，决定编号是 ADR-F32。没有改 `contracts/`、`reference/`，没有改 F26 的 `100` 判定，没有改 `reports/f26_acceptance_result.json` 的字节。协议断言仍留在父进程，记忆降级与验收条款冻结没有回退，`runner.cancel` 的撤销确认没有动。本机没有 live key。

SYS-08：`build_report` 读完整棵 JUnit。suite 计数必须和实际用例一致，至少有一条真正执行过的用例，必需用例都要出现在通过集里。`pass`、`fail`、`not_run`、`blocked` 分开。空套件和全跳过是 `not_run`，失败是 `fail`，计数对不上是 `blocked`。`live_ready` 还要当前 commit、环境、模式、配置哈希、JUnit 与验收结果哈希互相一致，并且引用的结果文件自己的 `live_ready` 为 true。旧 STATUS 不能把失败或缺失证据写成 live。`STATUS.json` 的 `readiness.live_ready` 现在是 `pending`，`f26.live_ready` 是 false：引用的结果仍是 `d694f89`，文件内 `live_ready` 为 false。文件 sha256 仍是 `52ffd4b2da3a463ddea421db53098b4aaa441d0e7d87d3fc9f900af1d325db38`。

SYS-03：`export_candidate`、`prepare_workspace`、`_stage` 只通过 `O_NOFOLLOW` 和目录描述符读取授权根里的普通文件。指向外部、指向内部、目录链接、fifo、以及根目录本身是符号链接，都会拒绝。合法项目树仍能导出和复制。评分器的协议发布和套件收紧仍在 `_publish_protocol`。

失败用例在变基后的第一笔提交，当时相对 `8b90363` 是 23 失败、1 个合法对照通过。决定见 ADR-F32。写出的目录是 `0o750`，uid 65534 只靠命名用户 ACL 进入；协议套件随后由 `_publish_protocol` 收成 `0o700`，nobody 读不到期望值。

变基到 `76fd71c` 之后的本机回归（PostgreSQL 17.11 pgvector 0.8.7，Temporal 1.9.1）：

```text
uv run --locked --no-build python scripts/verify_freeze.py
# exit 0
uv run --locked --no-build pytest -q tests/unit
# 226 passed
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 uv run --locked --no-build pytest -q tests/integration
# 340 passed, 1 warning
```

下一步：PR 保持 ready，不合并。等 CI（含 SonarCloud，不加抑制）绿。所有者在当前 head 重跑 live F26 之前，`live_ready` 保持 pending。

## SYS-06 记忆来源与 SYS-04 验收条款（分支 `cursor/r6-memory-provenance-110a`）

基线现为 `85d27d3`（PR #21 已合入，ADR-F30 归 SYS-02/07）。实现提交 `9b80aa5`。本决定改记 ADR-F31。只改 SYS-06 与 SYS-04。没有改 `verification.py`、技能评审、工作区导出、`acceptance_report`、搜索路由或 `skill.evaluate`。没有改 `contracts/`、`reference/`、`STATUS.json`。没有放宽断言，没有 skip 或 xfail。不改变 `live_ready`。

SYS-06：确认和更正继承 `provenance.sensitivity` 与 `source_artifact_ids`。显式降级是 `declassify`，要有一次性 `memory_declassify` 授权；已经是目标级别时拒绝且不消耗授权。`_is_project_test_run` 不看 JSON 的 `kind`。产物须已提交，重算哈希等于账本，正文不能自记失败，并且 `aether_verifier` 的 `test_run` 行把 PASS 绑到同一哈希。PASS 与 FAIL 并存则拒绝。正向路径：验证者账本绑定的 PASS 使记忆成为 `observed_test`，见 `tests/integration/test_r6_memory_contract.py` 的 `test_test_run_requires_verifier_ledger_bound_to_the_bytes`。`tests/integration/test_memory.py` 里没有账本的用户 JSON 期望改为 `proposed`，不再把 `kind=test_run` 当成通过。

SYS-04：有用户草案时冻结其中的验收条款和 `required_artifacts`。目标对不上就报错，不插入 `{criterion_id: goal_artifact, goal}`。没有草案时仍用自动合同。已有合同不改写。`human_review` 等不能自动通过的条款把目标完成降为 `UNVERIFIABLE`。验收版本仍是 `goal-artifact-9`。

先失败再修：同一段已提交 JSON 被内容寻址去重后，矛盾账本会绑到后来的 PASS 产物上，正向用例因此是假失败；已改成不同字节。已降到 standard 的行再请求 standard 是 `declassification_rejected`；仍为 high 的旧行使用已消费授权是 `declassification_unauthorized`。

变基到 `85d27d3` 后的本机回归（Postgres 17.11 + pgvector 0.8.7，Temporal 1.9.1，Docker 29.1.3，Hermes v0.22.1）：

```text
uv run --locked --no-build python scripts/verify_freeze.py                                              # exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'                         # Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit                                                         # 204 passed
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 \
  PATH="$HOME/.local/bin:.hermes/.venv/bin:$PATH" uv run --locked --no-build pytest -q tests/integration
# 340 passed
uv run --locked --no-build python scripts/doctor.py --require-services                                   # exit 0
```

没有加 Sonar 抑制。PR #22 已合入 main。

## SYS-02 协议评分与 SYS-07 指标校验（分支 `cursor/r6-grader-isolation-f31b`）

基线 `8b90363`。只关闭复审 SYS-02 与 SYS-07。没有改 `contracts/`、`reference/`、验收标准或 `STATUS.json`。没有改 SYS-01（search/evaluate）、SYS-03/08（export、stage、prepare_workspace、acceptance_report）、SYS-04/06（合同与记忆）所属实现。`reports/doctor.json` 的本机探测差异没有提交。

SYS-02：能归约成「探针 == 字面期望值」的套件，断言和期望值留在父进程；nobody 子进程只返回值，读不到套件。正确实现 PASS（`trust=isolated`，`security_certified`，`auto_promote` 为 false）。错误实现、pytest `Function.runtest` 补丁、旧继承 fd 伪造都 FAIL。不能归约的白盒 pytest 即使看起来通过也不是 PASS，`trust=cooperative`，不认证、不自动发布。`record_grade` 拒绝没有隔离认证的 PASS。

SYS-07：`judge` 对 families / ci_lower / success_delta / cost_ratio 做类型、有限数和 schema 范围检查。字符串 `"NaN"`、NaN、Inf、-Inf、bool、缺失和越界都不是 ELIGIBLE。原有门槛和候选/评测/报告/审批绑定不变。这不证明曾经走出未授权发布。

先失败再修：旧代码上指标用例 22 failed / 20 passed；协议错误实现与 pytest 补丁得到 PASS。

本机回归（Postgres 17.11 + pgvector 0.8.7，Temporal `1.9.1`）：

```text
uv run --locked --no-build python scripts/verify_freeze.py                         # exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'     # Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit                                   # 199 passed
AETHER_REQUIRE_SERVICES=1 PATH=.hermes/.venv/bin:$PATH uv run --locked --no-build pytest -q tests/integration
# 328 passed，2 failed：Playwright chromium 未安装（本分支未改 web）
# 安装后重跑这两条：2 passed。合计 330 passed
uv run --locked --no-build python scripts/doctor.py --require-services             # exit 0
```

环境变量：`AETHER_REQUIRE_SERVICES=1`，`AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres`，`AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233`。本机 Node 22，未重跑 web typecheck。

未覆盖、不能称为已修复：容器逃逸、ptrace 父进程、猜中期望值、不能归约的白盒断言。`os.kill(-1, SIGKILL)` 只出现在评分容器程序里，宿主机测试不执行它。SYS-01/03/04/05/06/08/09 保持审计状态，本分支不关单。决定见 ADR-F30。不改变 `live_ready`。

## SYS-01 公开入口接到真实检索，未实现的作业显式 unsupported（分支 `cursor/r6-entry-sys01-ac4b`）

基线 `8b90363`，变基到 `e2e4c6d`。没有改 `STATUS.json`、`contracts/`、`verification.py`、`acceptance_report.py`、`memory.py`。没有把 `live_ready` 改成通过。

- `POST /v1/projects/{id}/search` 在有 ACTIVE 索引时走 `authorised_search`，没有索引仍是 503 `index_unavailable`。
- 生产 worker 把已入队的 url / rss / local_document 采集跑到 SUCCEEDED 或 FAILED，并写出版本、分块和索引代。命令已经 DELIVERED、采集仍是 QUEUED 或 RUNNING 时，重启后按索引根目录的 `projects.json` 继续执行。
- 来源名单对得上的 Watch 变为 ACTIVE 后，在 worker 自己的任务队列上创建 Temporal schedule（间隔 `interval_seconds`），立刻跑第一次。水位变化才写通知和 `watch-run` 产物。
- `skill.evaluate` 与编码作业返回 422 `unsupported`，不写 outbox。`docs/08_api_ui.md` 的编码作业行改为 unsupported。决定见 ADR-F33（ADR-F30 已被 SYS-02/07 占用，ADR-F31 已被 SYS-04/06 占用，ADR-F32 已被 SYS-08/03 占用）。ADR-F27 里「保持 202 + QUEUED」的旧记录保留。
- 进程测试从公开 HTTP 开始，不直接调用内部 consumer。

本机回归（Postgres 17.11 + pgvector 0.8.7，Temporal dev server `SERVING`）：

```text
uv run --locked --no-build python scripts/verify_freeze.py                         # exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'     # Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit                                   # 227 passed
AETHER_REQUIRE_SERVICES=1 PATH=.hermes/.venv/bin:$PATH uv run --locked --no-build pytest -q tests/integration
# 343 passed，1 warning（pydantic ReadOnly，既有）
uv run --locked --no-build python scripts/doctor.py --require-services             # exit 0
(cd apps/web && pnpm typecheck)                                                    # exit 0（本机 Node 22；CI 使用 Node 24）
```

环境变量：`AETHER_REQUIRE_SERVICES=1`，`AETHER_ADMIN_DATABASE_URL` 指向本机 Postgres 17，`AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233`。`reports/doctor.json` 的本机探测差异没有提交。

剩余边界：github/arxiv 采集仍显式拒绝；水位没有变化时不发通知；持有 worker 数据库口令的人仍可以伪造账本。这些没有记成已修复。不改变 `live_ready`。

下一步：PR 标为 ready，不合并。等 CI（含 SonarCloud，不加抑制）绿。

## F26 缺事实不再记成引用失败（分支 `cursor/f26-missing-fact-1f84`）

基线 `887444a`（PR #18 已合入）。没有改 `contracts/`、`reference/`，也没有放宽「报告必须包含 `100`」。没有改 `STATUS.json` 的 `live_ready`。本机没有 live model key。所有者需要重跑 `scripts/run_f26_acceptance.py`。

PR #18 合入后的 live 运行里，比较报告没有写出数字 `100`。`_report_cites` 失败，`_research_verdict` 记成 `citation_mismatch`。现在：

- 报告里没有 `100`（包括写成「一百」）时，原因是 `missing_required_fact`。`citations_cover_sources` 仍为否，状态仍是 fail。
- 数字还在，但版本或引用不对，原因仍是 `citation_mismatch`。
- `finish_reason=length` 仍优先于缺事实。
- 研究提示要求每条来源写出笔记里的数值和单位，并写明 src-zh 与 src-en 都要写出数字 `100` 和单位。

`_report_cites` 里的 `100` 检查没有改。决定见 ADR-F29。

先失败再修：旧代码上，省略数字的验收原因是 `citation_mismatch`；提示里没有「每条来源都要写出笔记里的数值和单位」。

本机回归：

```text
uv run --locked --no-build python scripts/verify_freeze.py    # exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'  # Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit               # 151 passed
uv run --locked --no-build pytest -q tests/unit/test_f26_acceptance.py  # 30 passed
```

下一步：PR 标为 ready，不合并。等 CI（含 SonarCloud，不加抑制）绿。所有者重跑 live F26。

## F26 验收与研究路径的两处不稳定（分支 `cursor/f26-hardening-1f84`）

基线 `0767a5e`，实现提交 `bfca959`。没有改 `contracts/`、`reference/`、验收通过条件的判定口径，也没有改 `STATUS.json` 的 `live_ready`。本机没有 live model key，不能重跑真实 DeepSeek。所有者需要重跑 `scripts/run_f26_acceptance.py` 和 `scripts/run_live_task_check.py`。

两处修复：

- 版本字段除 `version` 加可选 `=` / `:` / `：` 加数字外，接受 `version 为 N`、`版本 N`、`版本号：N`、`version is N`。数字必须出现在同一分句里、并绑到对应的 source id。同一分句只有一个版本号时，这个数字绑到该分句里的每个 source id。错误版本、版本只写在另一条来源上、版本单独成句、或缺少引用，仍然失败。研究提示要求写成 `version=N`。
- 研究报告单次输出上限改为 2048 token（`RESEARCH_OUTPUT_TOKENS`）。编码和协议调用仍是 512。8 次研究上限是 16384，仍低于累计 20000 和 1 美元。网关读取 `finish_reason`；`length` 不把截断正文当成完整回答。F26 验收记 `output_truncated`。产品研究路径把任务标成人工复核，已知用量照常入账，截断正文不写入任务回答。决定见 `docs/DECISIONS.md` 的 ADR-F28。

先失败再修：在未改解析器和网关时，四种新表述、共享分句绑定、2048 上限、`version=` 提示，以及网关 `finish_reason` 断言都失败。错误版本、未绑定版本、缺少引用在旧代码上已经失败，修复后仍然失败。

本机回归（Postgres 17.11 + pgvector 0.8.7，Temporal dev server `SERVING`）：

```text
uv run --locked --no-build python scripts/verify_freeze.py                         # exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'     # Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit                                   # 145 passed
PATH=.hermes/.venv/bin:$PATH uv run --locked --no-build pytest -q tests/integration
# 324 passed，1 failed：test_hermes_compare_protocol.py::test_pinned_hermes_identity_and_local_protocol
# 身份探测在全量负载下得到 commit=None（与上次交接里同一条用例的超时相同，本分支没有改 Hermes 身份代码）
# 单独重跑该用例：1 passed
uv run --locked --no-build python scripts/doctor.py --require-services             # exit 0
(cd apps/web && pnpm typecheck)                                                    # exit 0（本机 Node 22；CI 使用 Node 24）
```

环境变量：`AETHER_REQUIRE_SERVICES=1`，`AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres`，`AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233`。

CI：`bfca959` 的 pack-and-unit、integration 和 SonarCloud 都通过。随后只改交接的 `9dddf59` 与上一轮同时跑集成，`test_pinned_hermes_identity_and_local_protocol` 再次在负载下失败（第一次身份探测已通过，`run_four_way` 里的第二次没有通过）。本分支没有改 Hermes 身份代码。

下一步：PR #18 已标为 ready，不合并。所有者在有 live key 的机器上重跑 F26 验收和 live 任务检查。

## 系统审计第一轮 · C 组 P2-04 收紧（分支 `cursor/sysfix-c2-f4de`）

PR #16 已合入 main `b735f28`。所有者批准了 P2-04 的三项收紧，并批准相应修改验收用例 `test_owner_can_roll_a_canary_back_through_the_api`。本分支从 `b735f28` 开出，决定与剩余风险写在 `docs/DECISIONS.md` 的 ADR-F27 P2-04 段。`STATUS.json` 的 `live_ready`、`product_engineering` 未改，没有新迁移。

- 回滚只回到曾部署过的版本：目标是 active 版本，或操作账本里有已确认的 `skill.promote` 曾把它放上 canary。
- 晋升要求不可变评测报告：verifier 在 `record_evaluation` 的事务里写 JSON 报告，哈希同时记在只有 verifier 能插入的评测行里；worker 晋升时核对命令哈希、评测行哈希、产物账本哈希三者相等，再重读字节重算，并核对报告指向本次评测与本候选版本。缺少任何一项都拒绝，且不消耗审批。
- `skill.evaluate` 保持现有契约 202 + QUEUED，不实现执行器；QUEUED 评测不能晋升。
- 为让验收用例先部署父版本，晋升可以替换已有 canary（须给出当前部署版本号与当前 canary 版本）。

先失败的证据：

| 提交 | P2-04 用例结果 |
| --- | --- |
| `0f4fb37` 只改测试 | 8 failed：无报告晋升被投递成功；其余因 `record_evaluation` 不能写报告而失败 |
| `0fccccc` 加报告写入、尚无校验 | 5 failed、5 passed：回滚到从未部署的 v1、无报告晋升、worker 改写账本哈希、替换磁盘字节都被投递成功；验收用例在 canary 上晋升 v2 被拒 |
| `88b4a12` 校验 | 10 passed |

「借用另一份报告的真实哈希」在旧代码上就被拒（旧代码只在有报告时比对哈希），作为反例保留。验收用例原有两条断言（回滚命令 DELIVERED、canary 指向 v1）不变，另加两个版本状态的断言；其余 P2-04 用例在需要晋升成功的位置改用真实报告哈希，这样每条用例失败的原因只剩它要测的那一项。

全量回归（head `a8013b4`，本机 Postgres 17 + Temporal dev server，环境变量同下一节）：

```text
uv run --locked --no-build python scripts/verify_freeze.py                         # exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'     # Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit                                   # 129 passed
PATH=.hermes/.venv/bin:$PATH uv run --locked --no-build pytest -q tests/integration  # 323 passed
uv run --locked --no-build python scripts/doctor.py --require-services             # exit 0
(cd apps/web && pnpm typecheck)                                                    # exit 0
```

integration 比 main 的 318 多 5 条：新增「从未部署的回滚」「无报告晋升」两条，以及「伪造报告」按三种伪造参数化的 3 条。下一步：等 CI 绿后把 PR 标为 ready，不合并。

## 系统审计第一轮 · C 组修复（分支 `cursor/sysfix-c-f4de`）

已 rebase 到 main `bbf2811`（含 PR #14 A 组的 P0/P1-01~03 修复与 Alembic `0012_artifact_identity`，以及 PR #15 B 组的 P1-04~06、P2-01/05/07 修复）。审计在 PR #13（`reports/audits/system_round1/`）。本组只修 P1-07、P1-08、P1-09、P2-04、P2-06 的 SSRF 网段与 MCP argv、P2-08；其余条目由另外两组处理，本分支没有碰。每项先把复现用例移植进 `tests/` 并确认失败，再修。决定与剩余风险见 `docs/DECISIONS.md` 的 ADR-F27（F25、F26 已由 A、B 使用）。`STATUS.json` 的 `live_ready`、`product_engineering` 未改。

| 条目 | 新测试 | 修复前 | 修复后 |
| --- | --- | --- | --- |
| P2-06 | `tests/unit/test_round1_p2_06_ssrf_and_mcp.py`（21） | 14 failed | 全过 |
| P2-08 | `tests/integration/test_round1_p2_08_bootstrap_passwords.py`（2） | 1 failed | 全过 |
| P1-08 | `tests/integration/test_round1_p1_08_migration_drift.py`（3） | 全部 failed | 全过 |
| P2-04 | `tests/integration/test_round1_p2_04_skill_lifecycle.py`（5） | 4 failed | 全过 |
| P1-09 | `tests/integration/test_round1_p1_09_backup_restore.py`（8） | 4 failed；审查补的 4 条 4 failed | 全过 |
| P1-07 | `tests/integration/test_round1_p1_07_history_replay.py`（8） | NondeterminismError | 全过 |

rebase 时的处理：

- 迁移改号为 `0013_runtime_patches`（down_revision `0012`），建库脚本 head 记 `0013`，`0012` 进入可升级旧标记。P1-08 增加「已在 `0012` 的库升级到 head」一例，原「已在 `0011`」一例保留。
- `durable_workflow.py` 保留 A 的 `bounded-activity-retry`（重试上限、心跳、`ArtifactError` 不重试），改为实例方法，补丁为真时同时证明是新版本。没有这一点，80f1d39 启动、start 与 pause 同时排队的历史在 prepare 之后会被当成首个版本回放，报 NondeterminismError（已用去掉该行的代码验证）。新增 80f1d39 的两份录制历史。
- `console_commands.py` 自动合并，A 的异常处理不变，晋升闸门在其上。

PR 标为 ready 后 Codex 在 `b87e6b9` 上提了 5 条 P1（没有 Critical）。已修 3 条，均先补失败用例再修：

- 恢复把被更正（superseded）的记忆改回可用：`memories.epistemic_status` 保留当前值。用例 `test_restore_does_not_revive_a_memory_corrected_after_the_backup`。
- 恢复把退役的索引代改回 ACTIVE，撞 `one_active_lexical_generation_per_project` 使整个恢复中止：`index_generations.state/activated_at` 保留当前值。用例 `test_restore_keeps_the_index_generation_activated_after_the_backup`。同类问题一起修：产物与任务产物的 `classification` 也保留当前值，否则记忆 claim 会变回可当资料的 `project_private`（用例 `test_restore_keeps_a_classification_decided_after_the_backup`）。
- 产物逐个替换中途失败会留下一半，且数据库已提交：改为先在同级暂存目录合并完整，数据库事务提交前才整体换入。用例 `test_a_restore_that_cannot_stage_every_file_changes_nothing`。

当时留给所有者决定的三项（`skill.evaluate` 的契约、回滚目标限于曾部署版本、晋升要求不可变评测报告）已在 PR #16 合并后获批，处理见上一节「P2-04 收紧」。

- B 没有改工作流和迁移，bbf2811 的工作流与 80f1d39 相同，不需要新的回放历史。B 的 `docs/06_security.md` 改动与本组的 SSRF/MCP 段落自动合并。

全量回归（head `4c38026`，本机 Postgres 17 + Temporal dev server）：

```text
export AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233
uv run --locked --no-build python scripts/verify_freeze.py                         # exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'     # Ran 76 tests, OK
uv run --locked --no-build pytest -q tests/unit                                   # 129 passed
PATH=.hermes/.venv/bin:$PATH uv run --locked --no-build pytest -q tests/integration  # 318 passed
uv run --locked --no-build python scripts/doctor.py --require-services             # exit 0
(cd apps/web && pnpm typecheck)                                                    # exit 0
```

合计 447 = main 的 400 + 本分支 47。同一 head 上第一次全量里 `test_hermes_compare_protocol::test_pinned_hermes_identity_and_local_protocol` 报 commit 为 None（身份探测子进程超时或失败时的返回值），单独重跑通过，integration 全量重跑 318 全过；本分支没有改 Hermes 相关代码。PR #13 的 `repro/`（main 未收录，临时放回跑）：46 passed、1 failed；`test_p1_02_unbounded_retry` 用 main 自己的工作流也同样失败，因为它借用的 P1-01 触发条件已被 A 修掉，任务直接 SUCCEEDED，A 的 P1-02 测试在 `tests/` 里通过。

SonarCloud：PR 之前那次失败是 abe0f5c 的新代码重复率 22.2%，来源是三份整段复制的旧版工作流代码夹具；1ba72d5 起换成录制的 JSON 事件历史，重复率 0.0%，质量门通过，没有加排除或抑制。

工作流以后任何改动都要加 patch，并在 `tests/fixtures/workflow_histories/` 加该版本的录制历史。

系统审计第一轮（PR #13 `reports/audits/system_round1/`）中 P1-04、P1-05、P1-06、P2-01、P2-05、P2-07 修在 `cursor/sysfix-b-d9aa`，最初基线 main `d6ed382`，PR #14（A 组）合入后已变基到 main `80f1d39`。P0、P1-01~03、P1-07~09、P2-04、P2-06、P2-08 由另外两个分支负责，本分支没有改。复现用例先作为一个提交移植进 `tests/integration/test_sysfix_*.py`，在修复前的代码上 20 个失败、8 个通过（通过的是对照组和保护性用例），之后每条一个提交。没有 skip、xfail 或放宽断言。ADR-F25 已被 A 组使用，本分支的裁决是 ADR-F26。本分支没有新增迁移。

- P1-04：每次执行带 `attempt_id`。只有 `sending` 的预留才记为 unknown；`dispatched`/`permitted` 的预留由重试重新定价并接管；网关在联系供应商前拒绝时释放预留并转人工复核。测试 `test_sysfix_p1_04_unsent_reservation.py`。
- P1-05：生成记录写入 `source_manifest`，验收器只按清单重读资料，清单缺失、字节变化、资料被删或提示哈希不符都是 `UNVERIFIABLE`。同一主语、单位、时段、比较关系的资料数值不同（中文数字归一化后）为 `conflicting_sources`，不判 PASS。验收版本 `goal-artifact-9`。测试 `test_sysfix_p1_05_verifier_evidence.py`。
- P1-06：评分器父进程不导入候选代码，pytest 在降权到 nobody 的子进程里跑，以退出码和随机路径 JUnit 报告为准，受信套件静态解析出的每个测试都要通过。剩余风险写在 `docs/06_security.md` §1：候选与 pytest 同进程，导入时改写 pytest 结果对象仍挡不住。测试 `test_sysfix_p1_06_grader_forgery.py`。
- P2-01：报告的 `model_mode`/`offline` 取自生成记录；未报用量为 unknown 并继续冻结，不判超额；LiteLLM 金额标为 `local_price_estimate` 并带 `pricing_version`。测试 `test_sysfix_p2_01_evidence_labels.py`。
- P2-05：模型令牌必须带 `task_id`、`request_key`、`attempt_id`；网关在同一事务里核对账本行、提示哈希、别名和输出上限后单次作废；任务停止即撤销。测试 `test_sysfix_p2_05_gateway_token.py`，`test_gateway.py`、`test_kernel.py` 改用已预留的令牌。
- P2-07：取消删除作业令牌和 job/gateway 容器，核对标签下无残留才是 `confirmed`，否则保持 requested 并报 `cancel_unconfirmed`；已取消作业再 start 直接返回 CANCELLED。测试 `test_sysfix_p2_07_runner_cancel.py`。

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 uv run --locked --no-build pytest -q -p no:cacheprovider tests/unit tests/integration
400 passed, 1 warning in 313.26s
EXIT:0
uv run --locked --no-build python scripts/verify_freeze.py              -> exit 0
uv run --locked --no-build python -m unittest discover -s tests -p 'test_*.py'   -> Ran 76 tests, OK
uv run --locked --no-build python scripts/doctor.py --require-services  -> exit 0
```

本机没有 live model key。`live_ready` 和 `product_engineering` 没有改动。验收版本、令牌绑定和用量标注都动了 live 路径，合入前需要监督者用真实 key 重跑：

```sh
uv run --locked --no-build python scripts/run_live_task_check.py --out reports/live_task_check.json
uv run --locked --no-build python scripts/run_f26_acceptance.py --out reports/f26_acceptance_result.json
```

重跑时重点看：真实供应商没回报 usage 时任务是否停在 unknown 而不是超额；`cost_source` 是否为 `local_price_estimate`；`goal-artifact-9` 的验收报告是否带 `source_manifest`。

系统审计第一轮里，本批在 `cursor/sysfix-a-p0-p1-7618` 修了 P0-01、P0-02、P1-01、P1-02、P1-03，以及 P2-02、P2-03、P2-06 的终态数据库约束。基线是 main `d6ed382`。细节在 `reports/audits/system_round1/REPAIR_RESULT.md`。P1-04 至 P1-09 和其余 P2 不在本批。`live_ready` 与 `product_engineering` 没有改成通过。`comparative_evidence` 仍是 `not_run`。

本机没有 live model key。不把 F26 或 `live_task_check` 标成失败。合入后仍要监督者用真实 key 重跑：

```sh
uv run --locked --no-build python scripts/run_live_task_check.py --out reports/live_task_check.json
uv run --locked --no-build python scripts/run_f26_acceptance.py --out reports/f26_acceptance_result.json
```

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 pytest -q tests/unit tests/integration
372 passed, 1 warning in 278.77s
EXIT:0
```

PR #10 与 PR #11 已由用户合并进 main，合并提交 `967b55f691af0559308a1c7d33d100d47ffde388`。main 上 pack-and-unit 与 integration 均为 success。F00–F27 仍是 done。`live_ready` 与 `comparative_evidence` 没有改成假绿；`comparative_evidence` 仍是 `not_run`。

PR #11 合并后 Codex 仍有未解决的 P1，修在 `cursor/audit-round5-codex-p1-7618`。多对象答案不能靠空主语通过；目标的每一部分要有自己的对象，不能只共享「限额」。pause/cancel 即使排在非控制命令后面也会被抽出来。`apply_task_control` 走独立控制线程池。派发许可在 `permitted` 阶段可以被已提交的停止撤销，撤销后不再调用供应商。尚未派发就到期的预留会释放。输出上限按剩余金额缩小。验收版本是 `goal-artifact-8`。细节在 `reports/audits/gpt_round5/REPAIR_RESULT.md`。

本机没有 live model key。不把 F26 或 `live_task_check` 标成失败，也不改 `live_ready`。合入后仍建议监督者用真实 key 重跑 `scripts/run_live_task_check.py` 和 `scripts/run_f26_acceptance.py`。

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 pytest -q tests/unit tests/integration
347 passed, 1 warning in 266.29s
EXIT:0
```

PR #9 已由用户合并进 main，合并提交 `aedbdd54dccaba39e79282f87c09bab6a6dcc873`。main 上当时 pack-and-unit 与 integration 均为 success。SonarCloud 对那个合并提交是 neutral（Quality Gate not computed）；PR 当时的 quality gate passed。

第五轮审计基线仍是合并提交 `aedbdd54dccaba39e79282f87c09bab6a6dcc873`。Codex 在 PR #9 上的 P1 与 R5-01 到 R5-05 在同一分支 `cursor/audit-round5-repairs-7618`。对象对调、时段改错、比较关系反转都不能成功；目标多问一项而资料没有时是 `unverifiable`。正确转述可以成功。空正文和 token 超额都把已知 token 计入总账。任务已经 PAUSED 或 CANCELLED 后，还没发出的调用不会再发出。已有答案的重试和最终成功提交都会再核对墙钟。原样引用去重后，`project_private` 资料仍能被选为来源。验收版本是 `goal-artifact-7`。细节在 `reports/audits/gpt_round5/REPAIR_RESULT.md`。

本机没有 live model key。不把 `live_task_check` 或 F26 标成失败，也不改 `live_ready`。R5 合入前尚需监督者用真实 key 重跑 `scripts/run_live_task_check.py` 和 `scripts/run_f26_acceptance.py`。

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 pytest -q tests/unit tests/integration
339 passed, 1 warning in 248.28s
EXIT:0
```

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 pytest -q tests/unit tests/integration
324 passed, 1 warning in 237.74s
EXIT:0
```

第四轮审计修复曾在 `cursor/audit-round4-repairs-7618`，基线 `07cc2ae`。`live_ready` 没有因为这些改动而变化。

`c32e4d3` 上的真实研究任务被误判失败：回答里的「资料1」被当成资料中没有的数字。引用标签不再参与这个检查。回答若把沸点写成九十度或别的数字，仍然失败，原因会写成 `unsupported_number:'…'`。该修正已随 PR #9 进入 main。F26 在那次已经通过。

研究调用行为变了：短引用不再单独判成功，显式来源损坏会停，预算按将发出的文本估算。监督者若要重跑，用原来的命令：

```sh
uv run --locked --no-build python scripts/run_live_task_check.py --out reports/live_task_check.json
uv run --locked --no-build python scripts/run_f26_acceptance.py --out reports/f26_acceptance_result.json
```

研究任务默认走 live 模型。PR #8 已合并为 `07cc2ae`。现场检查修复的 CI 绿头是 `185c527`。

`77551b4` 的 pull_request CI `38789787068` 里，`test_live_task_check_script_calls_the_fake_upstream` 退出码 3，`reason=api_or_worker_did_not_start`。API 其实已经在听。worker 立刻退出：产物目录是仓库里的 `data/live-task-check`，CI 检出在 `/home/runner` 下，`assert_storage_root` 拒绝宿主 home。当时结果里没有退出码和日志。脚本现在把产物目录放到 `mkdtemp`，启动失败会写下进程退出码和日志尾部。测试把 `HOME` 设成检出目录，所以再退回仓库 `data/` 会失败。假上游这条路径在 head `185c527` 的 CI 上通过：push `38793383253`（integration `116623417400`，pack-and-unit `116623417026`），pull_request `38793387951`（integration `116623434421`，pack-and-unit `116623433993`），SonarCloud 通过。没有把失败改成 `blocked`，也没有放宽断言。

监督者在 head `d694f89` 上跑了 F26，退出码 0，结果已按原字节写入 `reports/f26_acceptance_result.json`（文件 sha256 `52ffd4b2da3a463ddea421db53098b4aaa441d0e7d87d3fc9f900af1d325db38`）。同一头上的 `scripts/run_live_task_check.py` 退出码 1，原因是上传响应没有 `id`，只有 `artifact_id`。任务没有创建，模型没有被调用。脚本现在读取 `artifact_id`，异常结果记下 `step`、`error_type` 和去掉密钥后的 `error_message`。监督者在 head `7eb911b` 上用真实 key 跑了 `scripts/run_live_task_check.py`，退出码 0。`status=probed`，任务 `SUCCEEDED`，1 次 `research.call`，1 次验证，`cost_status=unknown`。原样结果在 `reports/live_task_check.json`，文件 sha256 是 `085b8b3224c305fd5ad0fece2069e939237d7ed04a8fc262862d61943fb8fc91`。文件里的 `live_ready` 是 false。这条脚本不改交付矩阵里的 `live_ready`。key 不在文件里。默认提供者仍是 live，`AETHER_INTAKE_PAUSE_SECONDS` 默认仍是 0。没有新的 Critical：测试不是固定返回，生产路径没有为了这个用例打开的测试钩子。

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 pytest -q tests/integration/test_live_task_script.py tests/integration/test_live_research.py tests/unit/test_live_task_check.py
14 passed, 2 warnings in 16.07s
```

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 pytest -q tests/unit/test_live_task_check.py tests/integration/test_live_task_script.py
4 passed in 5.61s
scripts/verify_freeze.py passed
```

监督者在自己的机器上跑：

```sh
export AETHER_DATABASE_URL='postgresql://aether_api:…@127.0.0.1:5432/aether'
export AETHER_WORKER_DATABASE_URL='postgresql://aether_worker:…@127.0.0.1:5432/aether'
export AETHER_VERIFIER_DATABASE_URL='postgresql://aether_verifier:…@127.0.0.1:5432/aether'
export AETHER_DISPATCHER_DATABASE_URL='postgresql://aether_dispatcher:…@127.0.0.1:5432/aether'
export AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233
export AETHER_LIVE_MODEL_BASE=https://api.deepseek.com/v1
export AETHER_LIVE_MODEL_ALIAS=deepseek-chat
export AETHER_LIVE_MODEL_KEY='只放在本机环境里'
uv run --locked --no-build python scripts/run_live_task_check.py --out reports/live_task_check.json
uv run --locked --no-build python scripts/run_f26_acceptance.py --out reports/f26_acceptance_result.json
```

本地全量：`288 passed`。CI 用本地假的 OpenAI 兼容上游，不代表 live 成功。

第三轮审计修复在 `cursor/audit-round3-repairs-7618`。基线 `4ba3b2f`。全量命令：

```text
AETHER_REQUIRE_SERVICES=1 AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 pytest -q tests/unit tests/integration
274 passed, 1 warning in 211.88s
```

`scripts/verify_freeze.py` 通过。细节在 `reports/audits/gpt_round3/REPAIR_RESULT.md`。脚本路径不是 live 模型。F26 未重跑。`budget` / `allowed_source_ids` 仍未被执行路径强制。

F04–F06 在全量套件通过后保持 done。四条 Critical（请求哈希、token 预留、连接重置、资源当前版本）的复现测试在 `tests/integration/test_budget.py` 与 `tests/integration/test_operations.py`。对照表仍是 `reports/f04_f06_criteria.md`。

## 全量测试（标 done 之前）

```text
AETHER_REQUIRE_SERVICES=1 uv run --locked --no-build pytest -q tests/unit tests/integration
...................................................................      [100%]
67 passed, 2 warnings in 12.57s
EXIT:0
```

警告是既有的 Starlette `httpx` 弃用提示，以及 Pydantic 对 `ChatCompletionReasoningItem` 的 `ReadOnly` 提示。没有跳过的集成用例。

## P1 之后的全量测试

```text
AETHER_REQUIRE_SERVICES=1 uv run --locked --no-build pytest -q tests/unit tests/integration
........................................................................ [100%]
72 passed, 2 warnings in 15.23s
EXIT:0
```

dispatcher 接上之后又跑了同一条全量命令：`74 passed, 2 warnings in 14.91s`，`EXIT:0`。

资源行锁和 httpx 传输错误之后：`78 passed, 2 warnings in 15.67s`，`EXIT:0`。派发前对 `resource_heads` 使用 `FOR UPDATE`。确认后的资源版本只经 `note_resource_version` 写入。`httpx.ConnectError`、`ReadTimeout`、`RemoteProtocolError` 以及它们的包装异常记为 unknown。

P1 覆盖：

- `aether_api` 不能写 operations、budget_accounts、model_requests、audit_events、verification_results、evaluation_runs；不能 UPDATE/DELETE command_outbox。新表不继承 DML。
- SUCCEEDED、FAILED、CANCELLED 不能改回 QUEUED、DRAFT、RUNNING。API 仍不能把任务推进到 DRAFT/QUEUED 以外。
- `ensure_database` 写入 `alembic_version=0004`。删掉版本行后再 `alembic upgrade head` 会在已存在的 `owners` 上失败。
- `AETHER_ALLOW_NON_LOOPBACK=1` 单独不能绑定 `0.0.0.0`，还要 Secure cookie 和 TLS 证书文件。
- 登录失败名额在密码校验前原子占用。8 个并发错误口令只有 5 个进入校验，其余 429。

## 状态

- F00、F02、F03、F04、F05、F06、F07：done
- F01 done。CPU 上对 `aether probe` 做了一次 BAAI/bge-m3 编码，`dimension_probed` 为 1024，revision 为 `5617a9f61b028005a4858fdac845db406aefb181`。OpenHands 仍是 partial，live 模型 not_run。
- F07 done。`aether_dispatcher` 把 `command_outbox` 投到真实 Temporal。Temporal 拒绝时行留在 DELIVERING，任务保持 QUEUED，不会被标成成功。同一个 command_id 再投递不会在 Workflow 里出现两次。
- F08 done。任务创建返回 202，状态保持 QUEUED，并经 dispatcher 进入真实 Temporal。SSE 用 Last-Event-ID 按 sequence 补齐，响应里有 pending command 和 projection_updated_at。审批决定由服务端核对 owner、哈希和版本。事件和产物不跨项目。全量：`83 passed, 2 warnings in 16.57s`，`EXIT:0`。对照表 `reports/f08_criteria.md`。
- F09 done。本地产物经真实存储和文本工具进入脚本网关，HTTP 调用 1 次，哈希与 `aether_verifier` 的 PASS/FAIL 写入验收表。过期候选在 actor 自报 PASS 时仍为 FAIL。worker 重启后重投同一命令，`research.call` 仍是 1 条。全量：`87 passed, 2 warnings in 17.84s`，`EXIT:0`。对照表 `reports/f09_criteria.md`。
- F10 done。HTTPS 把连接钉在解析出的地址上，证书和 SNI 仍核对原主机名。响应按流计数，超限即断开。RSS 在带资源限制的子进程里用 defusedxml 解析。Playwright 受控 profile 实际执行了页面脚本。`allow_hosts` 没有测试开关时拒绝。测试开关打开时，不在 `allow_hosts` 里的 `127.0.0.1` 仍拒绝，不会连上。`resource_heads` 的 `FOR UPDATE` 只是派发前预检。全量：`100 passed, 2 warnings in 24.21s`，`EXIT:0`。对照表 `reports/f10_criteria.md`。
- F11 done。项目设置用 `set_config(..., true)`，只在当前事务有效。PR #1 CI run `38676628928`：unit `32 passed`，integration `91 passed, 2 warnings in 35.83s`。SonarCloud quality gate OK，可靠性评级 1。对照表 `reports/f11_criteria.md`。
- 本地 MCP stdio 夹具已能完成 argv 拒绝、schema 隔离、真实 echo、超时 unknown、重连和密钥脱敏。F17 仍是 not_started：交付物要求官方 SDK 客户端，当前客户端不是官方 SDK。
- F12 done。没有测试产物的 `observed_test` 降为 proposed。同一 CI run 通过。对照表 `reports/f12_criteria.md`。
- F13 done。GitHub runner 上的真实容器测试通过：同一 job 只有一个容器，重启后重新挂上；容器内公网、元数据和 Docker socket 不可达，密钥不在环境里，只能打到该 job 的脚本网关。对照表 `reports/f13_criteria.md`。
- F14 done。PR #1 CI run `38678232085`：unit `32 passed`，integration `100 passed, 2 warnings in 45.73s`。SonarCloud quality gate OK。评分在沙箱里只跑绑定套件。对照表 `reports/f14_criteria.md`。
- F15 done。PR #1 CI run `38681057899`：unit `32 passed`，integration `102 passed, 2 warnings in 52.97s`。SonarCloud quality gate OK，可靠性、安全、可维护性都是 1。CodeGraph 1.6.2 的 CLI 在 `--network none` 容器里跑，包哈希已核对。当时产品开关关闭，那次记录里 `codegraph_enabled` 是 not_run。对照表 `reports/f15_criteria.md`。
- F16 done。PR #1 CI run `38682012230`：unit `32 passed`，integration `103 passed, 2 warnings in 70.39s`。SonarCloud quality gate OK。删除是 tombstone：visibility epoch 增加，BM25 generation 退休，已删 chunk 的向量被清空，推荐特征快照记为失效。晚到的向量和记忆文本写不回去。结果写明备份和 Temporal 历史还在。对照表 `reports/f16_criteria.md`。
- F14 done。PR #1 CI run `38683576919`：unit `32 passed`，integration `112 passed, 2 warnings in 70.42s`。SonarCloud quality gate OK。评分器用 `python -I`，先导入 pytest，再把 `/work/src` 加到 `sys.path` 末尾。顶层 `pytest.py` 和 `sitecustomize.py` 直接失败。隔离结果只认评分器写出的第一行。
- F16 done。同一 CI run。搜索缓存同时绑定 visibility epoch 和索引代，删除后不再返回已删内容。
- 当时 CodeGraph 产品开关关闭，那次记录里 `codegraph_enabled` 是 not_run。
- F17 done。PR #1 CI run `38684944139`：unit `34 passed in 8.20s`，integration `113 passed, 1 warning in 70.30s`。SonarCloud quality gate OK。进程崩溃后调用返回 unknown，后续调用不再挂起。服务器起不来是 `connect_failed`。
- F18 done。同一 CI run。未批准不建 Temporal schedule。水位不变不写通知。重复 trigger 只有一条站内通知。停止后不再派发。默认不发外部消息。
- F19 done。PR #1 CI run `38685299953`：unit `34 passed in 6.97s`，integration `114 passed, 1 warning in 67.18s`。SonarCloud quality gate OK。探索默认关闭。不称协同过滤。对照表 `reports/f19_criteria.md`。
- F14、F17、F20 done。PR #1 CI run `38686196972`：unit `40 passed in 10.06s`，integration `115 passed, 1 warning in 69.16s`。SonarCloud quality gate OK。评分结果只认父进程管道。MCP 注解不放宽本地风险和审批。技能包按需加载，未批准脚本不执行。那次记录里 `codegraph_enabled` 是 not_run。
- F21 done。PR #1 CI run `38686730319`：unit `40 passed in 7.73s`，integration `118 passed, 1 warning in 75.07s`。SonarCloud quality gate OK。对照表 `reports/f21_criteria.md`。
- F20、F21 done。PR #1 CI run `38687896639`：unit `40 passed in 7.43s`，integration `123 passed, 1 warning in 72.10s`。SonarCloud quality gate OK。密钥整段替换。脚本整目录哈希后在容器里用 `python -I` 执行。回滚中途失败时指针和 canary 状态都不提交。对照表 `reports/f20_criteria.md`、`reports/f21_criteria.md`。
- F22、F23、F27 在 PR #1 CI run `38694676859` 上是 done：unit `49 passed in 10.97s`，integration `136 passed, 1 warning in 97.37s`。SonarCloud quality gate OK。那次 head 是 `6bc678b`，随后 `5dde69a` 把 F24–F26 也标成 done。这次评审把后三项打回。
- F24 done。head `2513539` 的 PR CI run `38698706734` 和 push run `38698700686` 都成功，SonarCloud quality gate OK。CI 安装了 Hermes v0.22.1（提交 `297552a9d646119871391d202509822cd86330df`，归档 sha256 `45ebe864dbf65ecd31693a811ddd6e2e449b1878b835b563cf0a28d6a9c4bf38`）并核对了 `hermes --version`。当时四组对照还没跑，没有领先结论。
- F25 done。同一对 CI。恢复在同一事务里写回 `tables.json`，并把 `PENDING`/`DELIVERING` 改成 `STOPPED`。产物先复制到临时目录再改名。漏洞库仍是 offline not_run。
- F26 仍是 blocked，不是 done。`live_ready` 是 false。监督者在 head `4f1ca09` 上重跑了 `uv run --locked --no-build python scripts/run_f26_live.py --out reports/f26_live_result.json`，DeepSeek `deepseek-chat`，Docker 在场，退出码 0。原样结果在 `reports/f26_live_result.json`。key 不在文件里。3 次调用、1234 token，费用 unknown。
- 证据现在分得开：call-2 是 1539ms、哈希 `83ebbfa3…`，失败原因 `add(1, 2)=-1 expected 3`；call-3 是 1638ms、哈希 `ba1a531f…`，独立测试和恢复都通过。BM25、dense、RRF 都把 `chunk-apple` 放在第一，向量 revision `5617a9f61b028005a4858fdac845db406aefb181`。容器 `python:3.12-alpine`，flags 含 `--network none`，退出码 0，`network_errno` 101，`secret_present` false。
- 第一次编码失败是探针提示要求 `return a - b`，不是模型自己先完成任务再被测试打回。混合检索是三条短文冒烟，不是检索质量基准，也不是规格里的完整研究演示。编码也没有走授权仓库快照和 OpenHands。所以按 `docs/11_delivery.md`，F26 不能标 done。`live_ready` 要等 F26 通过，因此保持 false。
- `packages/storage/aether_storage/db.py` 的 `NullPool` 写在 `docs/06_security.md`：不用连接池是为了避免 RLS 会话串项目，代价是每次事务重新连接。
- 漏洞库仍是 offline not_run。`dac5c49` 那次失败原样留在 `reports/f26_acceptance_dac5c49.json`。CodeGraph 产品启用和 Hermes 四组对照的当前结论见下面两条，不以这一条旧交接为准。
- F26 done。监督者在 head `d694f89` 上重跑 `scripts/run_f26_acceptance.py`，退出码 0，`status=probed`。原样结果在 `reports/f26_acceptance_result.json`，文件 sha256 是 `52ffd4b2da3a463ddea421db53098b4aaa441d0e7d87d3fc9f900af1d325db38`。比较报告 sha256 是 `710c3053d6be9d52c18986aa3e13adfcd9d005b8ebe664ef69b3a183221b44fe`，completion 484 token。合计 3 次调用、1303 token。协议、现场 BGE 混合检索、OpenHands 1.54.0 补丁和 Linux 隔离都通过。key 不在文件里。`semantic_support` 是 `not_judged`，`cost_status` 是 `unknown`。按 `docs/11_delivery.md`，产品工程已经通过，F26 现在通过，所以 `live_ready` 是 passed。结果 JSON 里的 `live_ready` 仍是 false，脚本不自己改交付结论。此前 `cb22fbc` 那次也是退出码 0。
- CodeGraph 产品开关已由所有者打开。示例和功能矩阵仍是关闭。在 commit `2047af0` 上跑了 `uv run --locked --no-build python scripts/run_codegraph_product.py --out reports/f15_product_result.json`，退出码 0。索引 162 个文件、2674 个节点、7081 条边，库 8892416 字节，冷索引约 2.00 秒，状态 complete，版本 1.6.2。`build_report` 调用 `_counts`，调用方和被调用方与 AST 一致，没有多余边。`f26_acceptance.py` 对 `redact_secret` 的导入也被图谱记到。改快照文件后查询返回 `stale_snapshot`。索引前的文本搜索只命中快照内文件，原因是 `graph_unavailable`。容器带 `--network none`，遥测关闭。因此 `readiness.codegraph_enabled` 改为 passed。
- Hermes 四组探测已经跑过一次。监督者在 head `fcceba5` 上用 live key 跑了 `scripts/run_hermes_compare.py`，DeepSeek，`AETHER_LIVE_MODEL_BASE=https://api.deepseek.com/v1`，请求别名 `deepseek-chat`。原样结果在 `reports/hermes_compare_result.json`，sha256 `92149c0dd84fd60829d8a64e9bf59fb83ca52bbe3e102a25aa3399280fe7d3b2`。`hermes_identity` 是 verified，提交 `297552a9d646119871391d202509822cd86330df`，版本 v0.22.1。四组各 1 条 `DEV-COMPARE-SUM`，都答对。6 次计量调用，费用全部 unknown。`status=probed`。每组 n=1，Wilson 95% 区间是 0.20654329147389294–1.0（约 0.21–1.0），不足以判断领先。`comparative_evidence` 仍是 not_run，`superior` 仍是 null。请求的 model 是 `deepseek-chat`，上游返回的 model 是 `deepseek-flash`。key 不在文件里。`semantic_support` 仍是 not_judged。

## 审计一轮

基线 `b570f9197c650212a693f34a18d3729a04772f0d`。D01–D04 和 C01 的修复记录在 `reports/audits/gpt_round1/REPAIR_RESULT.md`。`STATUS.json` 没有改。

修复前，只跑审计回归：

```text
AETHER_REQUIRE_SERVICES=1 uv run --locked --no-build pytest -q tests/integration/test_audit_artifact_regressions.py --tb=line
6 failed in 1.99s
```

修复后全量：

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 uv run --locked --no-build pytest -q tests/unit tests/integration --tb=line
231 passed, 1 warning in 162.14s
EXIT:0
```

`scripts/verify_freeze.py` 在没有本地 `.hermes` 检出时 `passed`。`unittest discover -s tests -p 'test_*.py'` 76 项 OK。F26 live 没有重跑。下一步是看这条修复分支的 CI。

## 审计二轮

基线 `55fd636`。记录在 `reports/audits/gpt_round2/REPAIR_RESULT.md`。`STATUS.json` 没有改。

```text
AETHER_REQUIRE_SERVICES=1 AETHER_ADMIN_DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5432/postgres AETHER_TEMPORAL_ADDRESS=127.0.0.1:7233 uv run --locked --no-build pytest -q tests/unit tests/integration --tb=line
254 passed, 1 warning in 198.69s
EXIT:0
```

任务路径会离开 `QUEUED`。脚本提供者不是 live 模型，`live_ready` 不因此改变。F26 live 没有重跑。

## Hermes 对照审查修复

PR #4 已合入 main `9d22bb8`。Codex 的 P1 已改在 `services/worker/aether_worker/hermes_compare.py`：子进程环境是允许名单，`HOME` 和 `HERMES_HOME` 指向隔离目录；learned 不传 `--ignore-rules`，笔记写进 `memories/MEMORY.md`；`--toolsets bot_room` 加上空的 `platform_toolsets.cli`，不加载终端和文件工具；调用失败后已计量的 `gateway.calls` 仍进入报告；`stream` 和 `stream_options` 原样转发。P2 也改了：转发前预留 token，整段回复当一个 JSON 对象打分，四组共用 45 秒墙钟，记录上游返回的 model，开跑前核对钉住的 Hermes 提交和版本。

监督者已在 head `fcceba5` 用 live key 跑过一次四组探测，原样结果在 `reports/hermes_compare_result.json`。每组 n=1，Wilson 95% 区间约 0.21–1.0，不足以判断领先。`comparative_evidence` 仍是 not_run，`superior` 仍是 null，费用 unknown。请求别名 `deepseek-chat`，上游返回的 model 是 `deepseek-flash`。
