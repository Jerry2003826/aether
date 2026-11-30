"""Build the delivery report from JUnit, STATUS and an optional evidence bundle."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_BUNDLE_KIND = "f26_acceptance_bundle"


def _write_bundle_junit(text: str, destination: Path) -> None:
    destination.write_bytes(text.encode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    from aether_worker.acceptance_report import build_report

    parser = argparse.ArgumentParser()
    parser.add_argument("--junit", type=Path, default=ROOT / "reports" / "junit.xml")
    parser.add_argument("--status", type=Path, default=ROOT / "STATUS.json")
    parser.add_argument("--bundle", type=Path, default=ROOT / "reports" / "f26_acceptance_result_bundle.json")
    parser.add_argument("--binding", type=Path, help="optional legacy binding file; prefer --bundle")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix="aether-acceptance-") as temporary:
        junit = args.junit
        binding = json.loads(args.binding.read_text(encoding="utf-8")) if args.binding is not None else None
        if args.bundle.is_file():
            bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
            if bundle.get("kind") != _BUNDLE_KIND or not isinstance(bundle.get("junit"), str) or not isinstance(bundle.get("binding"), dict):
                raise SystemExit("invalid acceptance bundle")
            junit = Path(temporary) / "junit.xml"
            _write_bundle_junit(bundle["junit"], junit)
            binding = bundle["binding"]
        report = build_report(junit, args.status, binding=binding)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
