#!/usr/bin/env -S uv run --script
# Fleet-managed copy of fleet payload/github/check_windows_shell.py. Do not edit it here:
#      edit it there, then run `just sync` in fleet.
# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "pydantic>=2.12",
#     "pyyaml>=6.0.3",
# ]
# ///
"""Fail if a workflow step that can run on Windows reads `$NAME` without saying which shell it is for.

GitHub runs a step in bash on Linux and macOS but in PowerShell on Windows, where `$NAME` is not an
environment variable. It reads as empty, so `cargo build --target "$TARGET"` fails on Windows alone.
`shell: bash` makes the step mean the same everywhere; a step written for PowerShell says `shell: pwsh`.

A job can run on Windows if its `runs-on`, or the matrix that fills it, names Windows. A step whose
`if:` has `runner.os != 'Windows'` does not. A shell set in the job's or workflow's `defaults` counts.

This script judges the repo at the working directory, or at the repo root given as its only
argument.
"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import re
import sys

# Importing a sibling would otherwise leave a __pycache__ beside the delivered copies, an
# untracked directory in .fleet/ that nothing owns.
sys.dont_write_bytecode = True
_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
workflows = importlib.import_module("workflows")

_WINDOWS = "windows"
_MATRIX = "matrix."
_NOT_WINDOWS = re.compile(r"runner\.os\s*!=\s*'Windows'", re.IGNORECASE)
# `$NAME` or `${NAME}`, but not PowerShell's `$env:NAME` or GitHub's `${{ }}`.
_SHELL_VARIABLE = re.compile(r"\$(?!\{?env:)\{?[A-Za-z_]\w*", re.IGNORECASE)


def _can_run_on_windows(job: workflows.Job) -> bool:
    runs_on = json.dumps(job.runs_on, default=str)
    machines = runs_on + (json.dumps(job.strategy, default=str) if _MATRIX in runs_on else "")
    return _WINDOWS in machines.lower()


def problems(parsed_workflows: list[workflows.Parsed]) -> list[workflows.Problem]:
    """Each step, across the repo's workflows, that would read an empty variable on Windows."""
    return [
        workflows.Problem(
            parsed.path,
            f"job {name!r} can run on Windows, where {variable[0]} is not read by its shell; set `shell: bash`",
        )
        for parsed in parsed_workflows
        for name, job in parsed.workflow.jobs.items()
        if _can_run_on_windows(job) and not (job.defaults.run.shell or parsed.workflow.defaults.run.shell)
        for step in job.steps
        if not step.shell and not _NOT_WINDOWS.search(str(step.condition))
        if (variable := _SHELL_VARIABLE.search(step.run))
    ]


def run(root: pathlib.Path) -> int:
    """Judge the repo at `root`, print what is wrong with it, and return the exit status."""
    try:
        read = workflows.read(root)
    except workflows.GitError as error:
        print(f"FAIL  {root}: {error}")
        return 1
    found = [*read.problems, *problems(read.workflows)]
    for problem in found:
        print(f"FAIL  {problem.path}: {problem.message}")
    if found:
        return 1
    print("ok    every step that can run on Windows names its shell")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", type=pathlib.Path, default=pathlib.Path(), help="repo root (default: .)")
    return run(parser.parse_args().root)


if __name__ == "__main__":
    sys.exit(main())
