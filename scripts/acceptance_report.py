"""Build the delivery report from JUnit, STATUS and an optional evidence binding."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aether_worker.acceptance_report import build_report

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--junit", type=Path, default=ROOT / "reports" / "junit.xml")
    parser.add_argument("--status", type=Path, default=ROOT / "STATUS.json")
    parser.add_argument("--binding", type=Path, default=ROOT / "reports" / "acceptance-binding.json")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    binding = None
    if args.binding.is_file():
        binding = json.loads(args.binding.read_text(encoding="utf-8"))
    report = build_report(args.junit, args.status, binding=binding)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
