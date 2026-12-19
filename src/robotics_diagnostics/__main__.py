import argparse
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TextIO

from robotics_diagnostics.commands import CommandRunner, SubprocessRunner
from robotics_diagnostics.render import render_json, render_markdown
from robotics_diagnostics.report import ENV_NAMES, collect_report

EXIT_OK = 0
EXIT_REPORT_ERRORS = 1
EXIT_OUTPUT_FAILED = 2


def main(
    argv: Sequence[str] | None = None,
    *,
    runner: CommandRunner | None = None,
    environment: Mapping[str, str] | None = None,
    stdout: TextIO | None = None,
) -> int:
    parser = argparse.ArgumentParser(
        prog="robotics_diagnostics",
        description="Read-only ROS 2 graph report. It never publishes, calls services or launches.",
    )
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args(argv)

    env = environment if environment is not None else _ros_environment()
    report = collect_report(runner if runner is not None else SubprocessRunner(), env)
    text = render_json(report) if args.format == "json" else render_markdown(report)

    if args.output is not None:
        try:
            args.output.write_text(text, encoding="utf-8")
        except OSError:
            print("Could not write the output file.", file=sys.stderr)
            return EXIT_OUTPUT_FAILED
    else:
        (stdout if stdout is not None else sys.stdout).write(text)
    return EXIT_REPORT_ERRORS if report.has_errors else EXIT_OK


def _ros_environment() -> dict[str, str]:
    return {name: os.environ[name] for name in ENV_NAMES if name in os.environ}


if __name__ == "__main__":
    raise SystemExit(main())
