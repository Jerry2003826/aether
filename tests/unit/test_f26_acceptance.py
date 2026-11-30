import hashlib
import importlib.util
import json
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from aether_worker.f26_acceptance import (
    LIVE_ALIAS,
    LIVE_BASE,
    LIVE_KEY,
    MAX_CALLS,
    MAX_OUTPUT_TOKENS,
    MAX_TOTAL_TOKENS,
    QUERY,
    RESEARCH_OUTPUT_TOKENS,
    SNAPSHOT,
    _Gateway,
    _coding_prompt,
    _copy_snapshot,
    _forward_body,
    _hybrid,
    _local_check,
    _read_sources,
    _report_cites,
    _research_prompt,
    _research_verdict,
    run_f26_acceptance,
)

_RECORDED = Path(__file__).resolve().parents[2] / "reports" / "f26_acceptance_result.json"
_DAC5C49 = Path(__file__).resolve().parents[2] / "reports" / "f26_acceptance_dac5c49.json"
_RECORDED_REPORT_SHA = "db93defd5af32d96328eb28baf572736f2d83f2521dd9a9c354284c4ade62bcf"


def _encode(texts: list[str]) -> list[list[float]]:
    assert texts[0] == QUERY
    assert len(texts) == 4
    return [[1.0, 0.0], [0.9, 0.1], [0.8, 0.2], [0.0, 1.0]]


def _verify(tree: Path) -> dict[str, object]:
    source = (tree / "billing.py").read_text(encoding="utf-8")
    passed = "return a + b" in source
    stdout = "add(1, 2)=3\nPASS\n" if passed else "add(1, 2)=-1\nFAIL\n"
    return {
        "exit_code": 0 if passed else 1,
        "stdout": stdout,
        "passed": passed,
        "tree_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "runner": "docker",
        "image": "python:3.12-alpine",
        "flags": ["--network", "none", "--read-only", "--cap-drop", "ALL", "--pids-limit", "32"],
    }


def _protocol() -> dict[str, object]:
    return {
        "id": "chatcmpl-protocol",
        "model": "deepseek-chat",
        "choices": [
            {
                "message": {
                    "tool_calls": [
                        {"function": {"name": "cite_finding", "arguments": json.dumps({"claim": "pong", "citation_id": "none"})}}
                    ]
                }
            }
        ],
        "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18},
    }


def _isolate(secret: str) -> dict[str, object]:
    assert secret
    return {
        "status": "pass",
        "image": "python:3.12-alpine",
        "flags": ["--network", "none", "--read-only", "--cap-drop", "ALL", "--pids-limit", "32"],
        "exit_code": 0,
        "network_errno": 101,
        "secret_present": False,
        "reason": None,
    }


def _comparison() -> str:
    parts = ["两点都写沸点是 100。"]
    for item in _read_sources():
        if item["source_id"] == "src-piano":
            continue
        parts.append(
            f"{item['source_id']} version {item['version']} sha256 {item['content_sha256']} "
            f"offset {item['start_offset']}-{item['end_offset']}"
        )
    return " ".join(parts)


def _env(monkeypatch) -> None:
    monkeypatch.setenv(LIVE_KEY, "sk-live-SECRET")
    monkeypatch.setenv(LIVE_BASE, "http://127.0.0.1:9/v1")
    monkeypatch.setenv(LIVE_ALIAS, "deepseek-chat")


def test_caps_stay_under_one_dollar() -> None:
    assert MAX_CALLS == 8
    assert MAX_TOTAL_TOKENS == 20000
    assert MAX_OUTPUT_TOKENS == 512


def _phrased_report(template: str) -> str:
    lines = ["两点都写沸点是 100。"]
    for item in _read_sources():
        if item["source_id"] == "src-piano":
            continue
        written = template.format(version=item["version"])
        lines.append(
            f"{item['source_id']} {written} sha256 {item['content_sha256']} "
            f"offset {item['start_offset']}-{item['end_offset']}"
        )
    return "\n".join(lines)


@pytest.mark.parametrize(
    "phrase",
    [
        "version 为 {version}",
        "版本 {version}",
        "版本号：{version}",
        "version is {version}",
    ],
)
def test_version_phrasing_is_accepted(phrase: str) -> None:
    assert _report_cites(_phrased_report(phrase), _read_sources()) is True


def test_shared_clause_binds_one_version_to_each_named_source() -> None:
    sources = [item for item in _read_sources() if item["source_id"] in {"src-zh", "src-en"}]
    zh, en = sources
    report = (
        f"src-zh 与 src-en 的 version 为 {zh['version']}。"
        f"sha256 {zh['content_sha256']} 与 {en['content_sha256']}。"
        f"offset {zh['start_offset']}-{zh['end_offset']} 与 offset {en['start_offset']}-{en['end_offset']}。"
        "沸点是 100。"
    )
    assert _report_cites(report, _read_sources()) is True


def test_wrong_version_phrasing_is_rejected() -> None:
    report = _phrased_report("version 为 {version}").replace("version 为 1", "version 为 9")
    assert _report_cites(report, _read_sources()) is False


def test_version_bound_to_the_other_source_is_not_enough() -> None:
    sources = _read_sources()
    zh = next(item for item in sources if item["source_id"] == "src-zh")
    en = next(item for item in sources if item["source_id"] == "src-en")
    report = "\n".join(
        [
            "沸点是 100。",
            (
                f"src-zh 版本号：9 sha256 {zh['content_sha256']} "
                f"offset {zh['start_offset']}-{zh['end_offset']}"
            ),
            (
                f"src-en version is {en['version']} sha256 {en['content_sha256']} "
                f"offset {en['start_offset']}-{en['end_offset']}"
            ),
        ]
    )
    assert _report_cites(report, sources) is False


def test_missing_version_citation_is_rejected() -> None:
    lines = ["两点都写沸点是 100。"]
    for item in _read_sources():
        if item["source_id"] == "src-piano":
            continue
        lines.append(
            f"{item['source_id']} sha256 {item['content_sha256']} "
            f"offset {item['start_offset']}-{item['end_offset']}"
        )
    assert _report_cites("\n".join(lines), _read_sources()) is False


def test_unbound_version_phrase_is_not_a_citation() -> None:
    lines = ["version 为 1", "两点都写沸点是 100。"]
    for item in _read_sources():
        if item["source_id"] == "src-piano":
            continue
        lines.append(
            f"{item['source_id']} sha256 {item['content_sha256']} "
            f"offset {item['start_offset']}-{item['end_offset']}"
        )
    assert _report_cites("\n".join(lines), _read_sources()) is False


def test_research_report_cap_accepts_2048_tokens() -> None:
    raw, _dropped = _forward_body(
        json.dumps(
            {
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": "比较"}],
                "max_tokens": 2048,
            }
        ).encode(),
        "deepseek-chat",
    )
    assert json.loads(raw)["max_tokens"] == 2048
    assert RESEARCH_OUTPUT_TOKENS == 2048
    assert MAX_CALLS * RESEARCH_OUTPUT_TOKENS <= MAX_TOTAL_TOKENS
    over, _dropped = _forward_body(
        json.dumps(
            {
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": "比较"}],
                "max_tokens": 9000,
            }
        ).encode(),
        "deepseek-chat",
    )
    assert json.loads(over)["max_tokens"] == 2048


def test_research_prompt_requests_version_equals_form() -> None:
    prompt = _research_prompt(_read_sources(), ["src-zh", "src-en", "src-piano"])
    assert "version=" in prompt


def test_research_prompt_requires_numeric_value_and_unit_from_each_source() -> None:
    prompt = _research_prompt(_read_sources(), ["src-zh", "src-en", "src-piano"])
    assert "每条来源都要写出笔记里的数值和单位" in prompt
    assert "src-zh 和 src-en 都必须写出数字 100 和该笔记里的单位" in prompt


def test_length_finish_still_outranks_a_missing_fact() -> None:
    assert _research_verdict(False, "length", required_fact=False) == ("fail", "output_truncated")


def test_missing_number_is_not_labelled_citation_mismatch() -> None:
    report = _comparison().replace("沸点是 100", "沸点相同")
    assert "100" not in report
    assert _report_cites(report, _read_sources()) is False
    assert _research_verdict(False, None, required_fact=False) == ("fail", "missing_required_fact")


@pytest.mark.parametrize("fact", ["沸点相同", "沸点是一百"])
def test_omitted_required_number_is_missing_required_fact(monkeypatch, fact: str) -> None:
    _env(monkeypatch)

    def launch(prompt: str, _env: dict[str, str]) -> str:
        if "比较" in prompt:
            written = _comparison().replace("沸点是 100", fact)
            assert "100" not in written
            return written
        return "not-a-patch"

    report = run_f26_acceptance(encode=_encode, verify=_verify, launch=launch, protocol=_protocol, isolate=_isolate)
    assert report["research"]["status"] == "fail"
    assert report["research"]["citations_cover_sources"] is False
    assert report["research"]["reason"] == "missing_required_fact"
    assert report["status"] == "failed"


def test_wrong_citation_with_the_number_present_stays_citation_mismatch(monkeypatch) -> None:
    _env(monkeypatch)

    def launch(prompt: str, _env: dict[str, str]) -> str:
        if "比较" in prompt:
            written = _comparison().replace("version 1", "version 9")
            assert "100" in written
            return written
        return "not-a-patch"

    report = run_f26_acceptance(encode=_encode, verify=_verify, launch=launch, protocol=_protocol, isolate=_isolate)
    assert report["research"]["status"] == "fail"
    assert report["research"]["citations_cover_sources"] is False
    assert report["research"]["reason"] == "citation_mismatch"


class _FinishUpstream(BaseHTTPRequestHandler):
    finish_reason = "stop"
    content = "完整回答"

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        body = json.dumps(
            {
                "id": "chatcmpl-finish",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": _FinishUpstream.content},
                        "finish_reason": _FinishUpstream.finish_reason,
                    }
                ],
                "usage": {"prompt_tokens": 4, "completion_tokens": 8, "total_tokens": 12},
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: object) -> None:
        return


def _gateway_roundtrip(monkeypatch, *, finish_reason: str, content: str) -> tuple[int, dict, dict]:
    _FinishUpstream.finish_reason = finish_reason
    _FinishUpstream.content = content
    upstream = ThreadingHTTPServer(("127.0.0.1", 0), _FinishUpstream)
    upstream_thread = threading.Thread(target=upstream.serve_forever, daemon=True)
    upstream_thread.start()
    monkeypatch.setenv("AETHER_GATEWAY_TOKEN", "job-token")
    gateway = _Gateway(
        f"http://127.0.0.1:{upstream.server_address[1]}/v1/chat/completions",
        "sk-live",
        "deepseek-chat",
    )
    gateway_thread = threading.Thread(target=gateway.serve_forever, daemon=True)
    gateway_thread.start()
    request = urllib.request.Request(
        f"http://127.0.0.1:{gateway.server_address[1]}/v1/chat/completions",
        data=json.dumps(
            {"model": "deepseek-chat", "messages": [{"role": "user", "content": "比较"}], "max_tokens": 512}
        ).encode(),
        headers={"Authorization": "Bearer job-token", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                status = response.status
                payload = json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            status = exc.code
            payload = json.loads(exc.read().decode())
        assert gateway.calls
        return status, payload, gateway.calls[-1]
    finally:
        gateway.shutdown()
        gateway.server_close()
        upstream.shutdown()
        upstream.server_close()
        gateway_thread.join(timeout=2)
        upstream_thread.join(timeout=2)


def test_length_truncated_gateway_response_is_recorded(monkeypatch) -> None:
    status, payload, row = _gateway_roundtrip(monkeypatch, finish_reason="length", content="PARTIAL-REPORT")
    assert status == 200
    assert payload["choices"][0]["message"]["content"] == "PARTIAL-REPORT"
    assert row["finish_reason"] == "length"
    assert _research_verdict(True, "length") == ("fail", "output_truncated")


def test_stop_gateway_response_records_finish_reason(monkeypatch) -> None:
    _status, payload, row = _gateway_roundtrip(monkeypatch, finish_reason="stop", content="完整回答")
    assert payload["choices"][0]["message"]["content"] == "完整回答"
    assert row["finish_reason"] == "stop"
    assert _research_verdict(True, "stop") == ("pass", None)
    assert _research_verdict(False, None) == ("fail", "citation_mismatch")


def test_authorized_snapshot_fails_before_any_patch(tmp_path: Path) -> None:
    # This test's own directory: a fixed name under TMPDIR is shared with every other pytest session.
    destination = tmp_path / "aether-f26-snapshot-check"
    _copy_snapshot(destination)
    try:
        result = _local_check(destination)
    finally:
        shutil.rmtree(destination, ignore_errors=True)
    assert result["passed"] is False
    assert "add(1, 2)=-1" in result["stdout"]
    prompt = _coding_prompt(result["stdout"], (SNAPSHOT / "billing.py").read_text(encoding="utf-8"))
    assert "请改成 return a + b" not in prompt
    assert "return a - b" in prompt


def test_failed_acceptance_is_not_reused_and_key_stays_out_of_the_job(monkeypatch) -> None:
    _env(monkeypatch)
    original = (SNAPSHOT / "billing.py").read_bytes()
    seen = {"n": 0}

    def launch(prompt: str, env: dict[str, str]) -> str:
        assert "sk-live-SECRET" not in env.values()
        assert env["AETHER_JOB_TOKEN"] != "sk-live-SECRET"
        assert "请改成 return a + b" not in prompt
        if "比较" in prompt:
            assert "AETHER_ATTEMPT_DIR" not in env
            return _comparison()
        seen["n"] += 1
        path = Path(env["AETHER_ATTEMPT_DIR"]) / "billing.py"
        assert "add(1, 2)=-1" in prompt
        if seen["n"] == 1:
            path.write_bytes(original)
            return original.decode()
        path.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
        return "def add(a, b):\n    return a + b\n"

    report = run_f26_acceptance(encode=_encode, verify=_verify, launch=launch, protocol=_protocol, isolate=_isolate)
    encoded = json.dumps(report)
    assert "sk-live-SECRET" not in encoded
    assert report["live_ready"] is False
    assert report["scripted_substitute"] is True
    assert report["coding"]["status"] == "pass"
    assert report["coding"]["baseline"]["accepted"] is False
    assert report["coding"]["attempts"][0]["accepted"] is False
    assert report["coding"]["attempts"][0]["patch_writer"] == "unchanged"
    assert report["coding"]["attempts"][0]["reused_failed_tree"] is False
    assert report["coding"]["attempts"][1]["accepted"] is True
    assert report["coding"]["attempts"][1]["patch_writer"] == "openhands"
    assert report["coding"]["attempts"][1]["exit_code"] == 0
    assert report["coding"]["attempts"][1]["runner"] == "docker"
    assert "--network" in report["coding"]["attempts"][1]["flags"]
    assert report["coding"]["attempts"][0]["pre_patch_tree_sha256"] == report["coding"]["snapshot_sha256"]
    assert report["coding"]["attempts"][1]["pre_patch_tree_sha256"] == report["coding"]["snapshot_sha256"]
    assert report["coding"]["attempts"][0]["tree_sha256"] != report["coding"]["attempts"][1]["tree_sha256"]
    assert report["research"]["status"] == "pass"
    assert report["research"]["encoder"] == "injected"
    assert report["research"]["embedding_revision"] is None
    assert report["research"]["semantic_support"] == "not_judged"
    assert report["research"]["ranks"]["src-zh"] < report["research"]["ranks"]["src-piano"]
    assert report["research"]["ranks"]["src-en"] < report["research"]["ranks"]["src-piano"]
    assert {item["source_id"]: item["version"] for item in report["research"]["sources"]} == {
        "src-zh": 1,
        "src-en": 1,
        "src-piano": 1,
    }
    assert report["protocol"]["status"] == "pass"
    assert report["linux_isolation"]["exit_code"] == 0
    assert report["linux_isolation"]["network_errno"] == 101
    assert report["linux_isolation"]["secret_present"] is False
    assert [item["kind"] for item in report["calls_detail"]] == ["protocol", "coding", "coding", "research"]
    assert report["status"] == "probed"
    assert report["caps"]["spend_cap_usd"] == 1


def test_harness_does_not_apply_the_model_text_itself(monkeypatch) -> None:
    _env(monkeypatch)

    def launch(prompt: str, env: dict[str, str]) -> str:
        if "比较" in prompt:
            return _comparison()
        assert "AETHER_ATTEMPT_DIR" in env
        return '{"billing_py": "def add(a, b):\\n    return a + b\\n"}'

    report = run_f26_acceptance(encode=_encode, verify=_verify, launch=launch, protocol=_protocol, isolate=_isolate)
    assert report["coding"]["status"] == "fail"
    assert all(item["patch_writer"] == "unchanged" for item in report["coding"]["attempts"])
    assert all(item["accepted"] is False for item in report["coding"]["attempts"])
    assert report["status"] == "failed"
    assert report["live_ready"] is False


def test_missing_docker_does_not_spend_a_coding_call(monkeypatch) -> None:
    _env(monkeypatch)
    monkeypatch.setattr("aether_worker.f26_acceptance.shutil.which", lambda _name: None)

    def launch(prompt: str, env: dict[str, str]) -> str:
        assert "比较" in prompt
        assert "AETHER_ATTEMPT_DIR" not in env
        return _comparison()

    report = run_f26_acceptance(encode=_encode, launch=launch, protocol=_protocol, isolate=_isolate)
    assert report["coding"]["status"] == "not_run"
    assert report["coding"]["reason"] == "docker_missing"
    assert report["coding"]["attempts"] == []
    assert report["status"] == "incomplete"
    assert report["live_ready"] is False


def test_hybrid_uses_live_encoder_and_never_reads_measured_vectors(monkeypatch) -> None:
    def forbidden() -> dict[str, object]:
        raise AssertionError("F26 must not read measured vector overrides")

    monkeypatch.setattr("aether_worker.retrieval._measured", forbidden)
    monkeypatch.setattr("aether_worker.f26_acceptance.DIMENSION", 2)
    monkeypatch.setattr("aether_worker.f26_acceptance.encode_texts_live", _encode)
    result = _hybrid(_read_sources(), None)
    assert result["status"] == "pass"
    assert result["encoder"] == "live"


def test_gateway_drops_extra_fields_and_rejects_other_models() -> None:
    raw, dropped = _forward_body(
        json.dumps(
            {
                "model": "openai/deepseek-chat",
                "messages": [{"role": "user", "content": "ping"}],
                "max_completion_tokens": 50,
                "reasoning_effort": "low",
            }
        ).encode(),
        "deepseek-chat",
    )
    body = json.loads(raw)
    assert body["model"] == "deepseek-chat"
    assert body["max_tokens"] == 50
    assert "reasoning_effort" not in body
    assert dropped == ["reasoning_effort"]
    try:
        _forward_body(b'{"model":"gpt-4","messages":[]}', "deepseek-chat")
    except RuntimeError as exc:
        assert str(exc) == "model_rejected"
    else:
        raise AssertionError("other models must be rejected")


def test_secret_in_an_executor_error_is_redacted(monkeypatch) -> None:
    _env(monkeypatch)

    def launch(prompt: str, env: dict[str, str]) -> str:
        raise RuntimeError(f"boom {env.get('AETHER_JOB_TOKEN', '')} sk-live-SECRET")

    report = run_f26_acceptance(encode=_encode, verify=_verify, launch=launch, protocol=_protocol, isolate=_isolate)
    encoded = json.dumps(report)
    assert "sk-live-SECRET" not in encoded
    assert "[REDACTED]" in encoded
    assert report["status"] == "failed"
    assert report["live_ready"] is False


def test_dac5c49_report_cites_both_sources_with_equals_signs() -> None:
    payload = json.loads(_DAC5C49.read_text(encoding="utf-8"))
    report = payload["research"]["report"]
    sources = payload["research"]["sources"]
    assert hashlib.sha256(report.encode()).hexdigest() == _RECORDED_REPORT_SHA
    assert payload["status"] == "failed"
    assert payload["protocol"]["status"] == "pass"
    assert payload["coding"]["status"] == "pass"
    assert payload["coding"]["baseline"]["stdout"].startswith("add(1, 2)=-1")
    assert payload["coding"]["attempts"][0]["stdout"].endswith("PASS\n")
    assert payload["linux_isolation"]["status"] == "pass"
    assert payload["research"]["reason"] == "citation_mismatch"
    assert payload["research"]["citations_cover_sources"] is False
    assert payload["calls_detail"][2]["completion_tokens"] == 512
    assert payload["caps"]["max_output_tokens"] == 512
    assert report.endswith("src-en")
    assert "version 1" not in report
    assert "offset 0-92" not in report
    assert "version=1" in report
    assert "offset=0-92" in report
    assert "offset=0-283" in report
    assert _report_cites(report, sources) is True
    english = sources[1]["content_sha256"]
    assert _report_cites(report.replace(english, "0" * 64), sources) is False
    assert _report_cites(report.replace("offset=0-283", "offset=0-999"), sources) is False
    assert _report_cites(report.replace("version=1", "version=9"), sources) is False
    assert _report_cites(report.replace("100", "九十"), sources) is False


def test_missing_key_is_blocked(monkeypatch) -> None:
    monkeypatch.delenv(LIVE_KEY, raising=False)
    monkeypatch.delenv(LIVE_BASE, raising=False)
    monkeypatch.delenv(LIVE_ALIAS, raising=False)
    report = run_f26_acceptance()
    assert report["status"] == "blocked"
    assert report["live_ready"] is False
    assert report["scripted_substitute"] is False


def test_script_writes_blocked_result_without_calling_out(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv(LIVE_KEY, raising=False)
    monkeypatch.delenv(LIVE_BASE, raising=False)
    monkeypatch.delenv(LIVE_ALIAS, raising=False)
    path = Path("scripts/run_f26_acceptance.py")
    spec = importlib.util.spec_from_file_location("run_f26_acceptance", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    destination = tmp_path / "f26_acceptance_result.json"
    module.RESULT_PATH = destination
    try:
        module.main(["--out", "reports/somewhere-else.json"])
    except SystemExit as exc:
        assert str(exc) == "out must be reports/f26_acceptance_result.json"
    else:
        raise AssertionError("other output paths must be rejected")
    before = _RECORDED.read_bytes()
    code = module.main(["--out", "reports/f26_acceptance_result.json"])
    written = json.loads(destination.read_text(encoding="utf-8"))
    assert code == 2
    assert written["status"] == "blocked"
    assert written["live_ready"] is False
    assert _RECORDED.read_bytes() == before


def test_script_can_write_evidence_named_after_current_head(tmp_path: Path, monkeypatch) -> None:
    """The recorded evidence name reports/f26_acceptance_result_<head>.json is a valid --out."""
    monkeypatch.delenv(LIVE_KEY, raising=False)
    monkeypatch.delenv(LIVE_BASE, raising=False)
    monkeypatch.delenv(LIVE_ALIAS, raising=False)
    spec = importlib.util.spec_from_file_location("run_f26_acceptance", Path("scripts/run_f26_acceptance.py"))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    repo = tmp_path / "repo"
    repo.mkdir()
    env = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "PATH": "/usr/bin:/bin:/usr/local/bin"}
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, env=env)
    subprocess.run(["git", "-C", str(repo), *ident, "commit", "-q", "--allow-empty", "-m", "x"], check=True, env=env)
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, env=env, capture_output=True, text=True).stdout.strip()
    module.ROOT = repo
    module.RESULT_PATH = tmp_path / "default.json"
    before = _RECORDED.read_bytes()
    for short in (head[:7], head):
        code = module.main(["--out", f"reports/f26_acceptance_result_{short}.json"])
        written = json.loads((repo / "reports" / f"f26_acceptance_result_{short}.json").read_text(encoding="utf-8"))
        assert code == 2
        assert written["status"] == "blocked"
        assert written["live_ready"] is False
    assert not module.RESULT_PATH.exists()
    other = "0" * 7 if not head.startswith("0000000") else "1" * 7
    upper = head[:7].upper()
    if upper == head[:7]:
        upper = "A" + head[1:7]
    for bad in (
        f"reports/f26_acceptance_result_{other}.json",
        f"reports/f26_acceptance_result_{head[:6]}.json",
        f"reports/f26_acceptance_result_{upper}.json",
        f"reports/f26_acceptance_result_{head[:7]}.verdict.json",
        f"reports/f26_acceptance_result_{head[:7]}.approval.json",
        f"reports/x/f26_acceptance_result_{head[:7]}.json",
        f"{repo}/reports/f26_acceptance_result_{head[:7]}.json",
    ):
        try:
            module.main(["--out", bad])
        except SystemExit as exc:
            assert str(exc) == "out must be reports/f26_acceptance_result.json", bad
        else:
            raise AssertionError(f"{bad} must be rejected")
    assert _RECORDED.read_bytes() == before
