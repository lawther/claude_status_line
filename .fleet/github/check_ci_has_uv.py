#!/usr/bin/env -S uv run --script
# Fleet-managed copy of fleet payload/github/check_ci_has_uv.py. Do not edit it here:
#      edit it there, then run `just sync` in fleet.
# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "pydantic>=2.12",
#     "pyyaml>=6.0.3",
# ]
# ///
"""Fail if a job in this repo's workflows runs uv without installing it.

Every fleet gate runs its checks with `uv run --script`, so a job that runs `just precommit`
without uv exits 127 while every local run stays green. Every workflow is judged, not only CI:
a release workflow that cannot run its gate stops the release.

Each job is judged alone, because each runs on its own machine: uv installed in one job is not
there in another, needed or not. A step reaches uv by running `uv` or `uvx` itself, or through a
`just` recipe that does, by its dependencies and its own `just` calls to any depth. An
`astral-sh/setup-uv` step must come before it, and must not be conditional unless the step that
reaches uv has the same condition. A job whose steps never reach uv needs no install.

A script that a recipe runs is not opened, so uv called only from inside one is not seen. A job
that calls a reusable workflow has no steps of its own; the called workflow is judged in its file.

This script judges the repo at the working directory, or at the repo root given as its only
argument.
"""

from __future__ import annotations

import argparse
import importlib
import pathlib
import re
import sys

# Importing a sibling would otherwise leave a __pycache__ beside the delivered copies, an
# untracked directory in .fleet/ that nothing owns.
sys.dont_write_bytecode = True
_HERE = pathlib.Path(__file__).resolve().parent
_CORE = _HERE.parent / "core"
for _directory in (_HERE, _CORE):
    if str(_directory) not in sys.path:
        sys.path.insert(0, str(_directory))
check_recipes_wired = importlib.import_module("check_recipes_wired")
just_dump = importlib.import_module("just_dump")
workflows = importlib.import_module("workflows")

_SETUP_UV = "astral-sh/setup-uv@"
# With an argument, and as a word of its own: `uv.lock`, `setup-uv` and `command -v uv` run nothing.
_RUNS_UV = re.compile(r"(?<![\w./-])uvx?[ \t]+[\w-]")


def reaches_uv(script: str, justfile: just_dump.Dump) -> bool:
    """True if `script` runs uv, itself or through a recipe in `justfile`."""
    return any(_RUNS_UV.search(commands) for commands in just_dump.reached_commands(script, justfile))


def lacks_uv(job: workflows.Job, justfile: just_dump.Dump) -> bool:
    """True if a step of `job` reaches uv before a step that is sure to have installed it."""
    installed_when: set[str] = set()
    for step in job.steps:
        condition = str(step.condition)
        if step.uses.startswith(_SETUP_UV):
            installed_when.add(condition)
        elif not installed_when & {"", condition} and reaches_uv(step.run, justfile):
            return True
    return False


def problems(parsed_workflows: list[workflows.Parsed], justfile: just_dump.Dump) -> list[workflows.Problem]:
    """Each job, across the repo's workflows, that runs uv without installing it."""
    return [
        workflows.Problem(
            parsed.path, f"job {name!r} runs uv, itself or through a recipe, without {_SETUP_UV[:-1]} before it"
        )
        for parsed in parsed_workflows
        for name, job in parsed.workflow.jobs.items()
        if lacks_uv(job, justfile)
    ]


def run(root: pathlib.Path) -> int:
    """Judge the repo at `root`, print what is wrong with it, and return the exit status."""
    path = check_recipes_wired.find_justfile(root)
    try:
        read = workflows.read(root)
        justfile = just_dump.read(path) if path else just_dump.Dump(recipes={})
    except (workflows.GitError, just_dump.JustError) as error:
        print(f"FAIL  {root}: {error}")
        return 1
    found = [*read.problems, *problems(read.workflows, justfile)]
    for problem in found:
        print(f"FAIL  {problem.path}: {problem.message}")
    if found:
        return 1
    print("ok    every workflow job that runs uv installs it first")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", type=pathlib.Path, default=pathlib.Path(), help="repo root (default: .)")
    return run(parser.parse_args().root)


if __name__ == "__main__":
    sys.exit(main())
