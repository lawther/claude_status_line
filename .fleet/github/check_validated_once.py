#!/usr/bin/env -S uv run --script
# Fleet-managed copy of fleet payload/github/check_validated_once.py. Do not edit it here:
#      edit it there, then run `just sync` in fleet.
# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "pydantic>=2.12",
#     "pyyaml>=6.0.3",
# ]
# ///
"""Fail if a workflow checks something `just precommit` does not, or checks the same code twice.

A check only a workflow runs fails there first, where no commit could have shown it. A release that
runs the gate again spends minutes on code its release PR has already proved.

A CI workflow is one that runs on pull requests or on pushes to a branch, other than release-please's.
In it:

- A job installs its tools, then runs `just precommit`, and nothing else. The actions and setup
  commands allowed are listed below. The job that fails unapproved pull requests may stay, and a
  job may build the Docker image without pushing it, which is too heavy for every commit.
- Across the repo's CI workflows, one step runs `just precommit`. A matrix of machines is one step.
- That step is not conditional and may not fail quietly, because `verify-release-tested` takes the
  run's success as proof that it passed. Its job may be conditional only to skip release merges, and
  then must be the workflow's only job: a run with one job passed and another skipped is a success.
- If it runs on pushes to main, it does skip release merges, whose files the release PR tested.

In every other workflow:

- Nothing runs `just precommit` or calls a CI workflow. `just verify-release-tested <tag>` proves that
  CI passed the release's exact code.
- Each lint, type-check, test or build command, run by a step or by a recipe it reaches, is one that
  `just precommit` reaches too. Only the output directory may differ. Two builds are exempt: a cargo
  build that names its `--target`, because one machine cannot build them all, and a Docker image
  that a CI workflow builds.

Commands are recognised by name, so a tool not listed below is not seen outside CI, and neither is one
run from inside a script. A command `precommit` runs only sometimes counts as one it runs.

This script judges the repo at the working directory, or at the repo root given as its only
argument.
"""

from __future__ import annotations

import argparse
import importlib
import pathlib
import re
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

# Importing a sibling would otherwise leave a __pycache__ beside the delivered copies, an
# untracked directory in .fleet/ that nothing owns.
sys.dont_write_bytecode = True
_HERE = pathlib.Path(__file__).resolve().parent
_CORE = _HERE.parent / "core"
for _directory in (_HERE, _CORE):
    if str(_directory) not in sys.path:
        sys.path.insert(0, str(_directory))
actions_refs = importlib.import_module("actions_refs")
check_ci_triggers = importlib.import_module("check_ci_triggers")
check_recipes_wired = importlib.import_module("check_recipes_wired")
just_dump = importlib.import_module("just_dump")
workflows = importlib.import_module("workflows")

_PRECOMMIT = "precommit"
_LOCAL_PREFIX = "./"
_RELEASE_PLEASE_ACTION = "googleapis/release-please-action@"
_DOCKER_BUILD_ACTION = "docker/build-push-action@"
_PULL_REQUEST_EVENTS = frozenset({"pull_request", "pull_request_target", "merge_group"})
_PUSH = "push"

# What a CI job may use and run before the gate. A tool or dependency install belongs here; a check
# belongs in the repo's `precommit` recipe.
_SETUP_ACTIONS = (
    "actions/checkout@",
    "actions/create-github-app-token@",
    "actions/setup-node@",
    "actions/setup-python@",
    "astral-sh/setup-uv@",
    "docker/login-action@",
    "docker/setup-buildx-action@",
    "dtolnay/rust-toolchain@",
    "swatinem/rust-cache@",
    "taiki-e/install-action@",
)
_SETUP_COMMAND = re.compile(
    r"cd \S+"
    r"|npm ci"
    r"|npx -y npm@\d+ install -g npm@\d+"
    r"|rustup toolchain install"
    r"|uv sync(?: --?[\w-]+(?:[ =][\w-]+)?)*"
    # casey_ai's, which downloads the vaultscribe CLI its tests run under.
    r"|just install-vs"
)
_RUNS_PRECOMMIT = re.compile(r"just (?:(?:-\S+|\w+=\S+) )*precommit")

_CHECK_COMMAND = re.compile(
    r"(?<![\w./@-])(?:"
    r"(?:npm|pnpm|yarn)(?: --?[\w-]+(?:[ =]\S+)?)* (?:test|(?:run )?(?:build|check|fmt|format|lint|test|type-?check)[\w:-]*)"
    r"|(?:biome (?:check|ci|format|lint)|eslint|prettier|tsc|vitest|jest|playwright test|vite build|node --test)"
    r"|(?:pytest|mypy|pyright|ty check|ruff (?:check|format)|uv build|hatch build|python -m (?:build|pytest|unittest))"
    r"|cargo (?:\+\S+ )?(?:build|check|clippy|fmt|test|nextest run)"
    r"|go (?:build|test|vet)"
    r"|(?:actionlint|shellcheck)"
    r")(?![\w-])(?! --version)[^\n]*"
)
_BUILDS_IMAGE = re.compile(r"(?<![\w./-])docker (?:buildx )?build(?![\w-])")
_PUSHES_IMAGE = re.compile(r"(?<![\w./-])docker push\b|(?<!\S)--push\b|\btype=registry[^\n]*\bpush=true\b")
_SEPARATOR = re.compile(r"&&|\|\||[;|()\n]")
_REDIRECT = re.compile(r"\s*\d?>+\s*\S+")
_OUTPUT_DIRECTORY = re.compile(r"""\s--?out-?dir[ =](?:"[^"]*"|'[^']*'|\S+)|\s--emptyOutDir\b""", re.IGNORECASE)
_NAMES_TARGET = re.compile(r"cargo\b[^\n]*\s--target[ =]")
_NON_RUNNING = re.compile(r"^\s*(?:echo|printf)\b(?![^\n]*\$\()")

_RELEASE_MERGE = "!startsWith(github.event.head_commit.message, 'chore(main): release')"


def _is_ci(workflow: workflows.Workflow) -> bool:
    """True if `workflow` runs on changes, rather than to release or by hand."""
    if any(step.uses.startswith(_RELEASE_PLEASE_ACTION) for job in workflow.jobs.values() for step in job.steps):
        return False
    push = workflow.triggers.get(_PUSH)
    return bool(_PULL_REQUEST_EVENTS & set(workflow.triggers)) or (push is not None and not push.tags_only)


def _simple_commands(script: str) -> list[str]:
    """Each command in `script`, alone and with its spacing normalised."""
    parts = _SEPARATOR.split(_REDIRECT.sub("", just_dump.commands(script)))
    return [" ".join(part.split()) for part in parts if part.strip() and not _NON_RUNNING.match(part)]


def _check_commands(script: str) -> Iterator[str]:
    """Each lint, type-check, test or build command in `script`, without its output directory."""
    for command in _simple_commands(script):
        found = _CHECK_COMMAND.search(command)
        if found and not _NAMES_TARGET.match(found[0]):
            yield _OUTPUT_DIRECTORY.sub("", found[0]).removesuffix(" --").strip("'\" ")


def _reached_checks(script: str, justfile: just_dump.Dump) -> set[str]:
    return {check for commands in just_dump.reached_commands(script, justfile) for check in _check_commands(commands)}


def _reaches_precommit(script: str, justfile: just_dump.Dump) -> bool:
    called = just_dump.reached_recipes(just_dump.called(script, justfile), justfile)
    return _PRECOMMIT in called or any(_RUNS_PRECOMMIT.fullmatch(command) for command in _simple_commands(script))


def _builds_image(step: workflows.Step, justfile: just_dump.Dump) -> bool:
    return step.uses.startswith(_DOCKER_BUILD_ACTION) or any(
        _BUILDS_IMAGE.search(commands) for commands in just_dump.reached_commands(step.run, justfile)
    )


def _only_builds_image(step: workflows.Step, justfile: just_dump.Dump) -> bool:
    """True if `step` builds the Docker image, pushes nothing and runs no other check."""
    if step.uses:
        return _builds_image(step, justfile) and str(step.inputs.get("push", False)).lower() == "false"
    reached = list(just_dump.reached_commands(step.run, justfile))
    return (
        _builds_image(step, justfile)
        and len(_simple_commands(step.run)) == 1
        and not any(_PUSHES_IMAGE.search(commands) for commands in reached)
        and not _reached_checks(step.run, justfile)
    )


def _expression(condition: str | bool) -> str:
    return str(condition).strip().removeprefix("${{").removesuffix("}}").strip()


def _precommit_steps(job: workflows.Job) -> list[workflows.Step]:
    return [
        step for step in job.steps if any(_RUNS_PRECOMMIT.fullmatch(command) for command in _simple_commands(step.run))
    ]


def _step_problem(step: workflows.Step, justfile: just_dump.Dump) -> str:
    """What `step` does in a CI job beyond setting up and running the gate, or nothing."""
    if _only_builds_image(step, justfile):
        return ""
    if step.uses:
        return "" if step.uses.lower().startswith(_SETUP_ACTIONS) else f"uses {step.uses.split('@')[0]}"
    return next(
        (
            f"runs `{command}`"
            for command in _simple_commands(step.run)
            if not _SETUP_COMMAND.fullmatch(command) and not _RUNS_PRECOMMIT.fullmatch(command)
        ),
        "",
    )


def _ci_job_messages(name: str, job: workflows.Job, workflow: workflows.Workflow) -> Iterator[str]:
    """What is wrong with the CI job that runs the gate."""
    if any(step.condition or step.continue_on_error for step in _precommit_steps(job)) or job.continue_on_error:
        yield f"job {name!r} can pass without `just precommit` passing; drop the step's `if:` and `continue-on-error:`"
    skips_release_merges = _expression(job.condition) == _RELEASE_MERGE
    if job.condition and not skips_release_merges:
        yield f"job {name!r} may be skipped; its only `if:` can be `${{{{ {_RELEASE_MERGE} }}}}`"
    elif job.condition and len(workflow.jobs) > 1:
        yield f"job {name!r} skips release merges, so must be the only job: another could make the skipped run a success"
    push = workflow.triggers.get(_PUSH)
    if push is not None and push.includes(check_ci_triggers.MAIN) and not job.condition:
        yield (f'job {name!r} tests a release again when its PR is merged; give it `if: "${{{{ {_RELEASE_MERGE} }}}}"`')


def ci_problems(parsed_workflows: list[workflows.Parsed], justfile: just_dump.Dump) -> list[workflows.Problem]:
    """What the repo's CI workflows run besides one `just precommit`."""
    found = []
    gates = 0
    for path, workflow, _ in parsed_workflows:
        for name, job in workflow.jobs.items():
            if job.uses:
                found.append(workflows.Problem(path, f"job {name!r} calls {job.uses}; CI runs only `just precommit`"))
            for step in job.steps:
                if check_ci_triggers.fails_other_pull_requests(step):
                    continue
                if problem := _step_problem(step, justfile):
                    found.append(
                        workflows.Problem(
                            path,
                            f"job {name!r} {problem}; CI runs only `just precommit`, so move a check into that recipe",
                        )
                    )
            if steps := _precommit_steps(job):
                gates += len(steps)
                found += [workflows.Problem(path, message) for message in _ci_job_messages(name, job, workflow)]
    if parsed_workflows and gates != 1:
        found.append(
            workflows.Problem(actions_refs.WORKFLOWS_DIR, f"{gates} CI steps run `just precommit`; exactly one must")
        )
    return found


def release_problems(
    parsed_workflows: list[workflows.Parsed], ci: list[workflows.Parsed], justfile: just_dump.Dump
) -> list[workflows.Problem]:
    """What the repo's other workflows check again, or check first."""
    found = []
    gate_checks = {
        check
        for name in just_dump.reached_recipes([_PRECOMMIT], justfile)
        for check in _check_commands(justfile.body_text(justfile.recipes[name]))
    }
    ci_calls = {f"{_LOCAL_PREFIX}{parsed.path}" for parsed in ci}
    ci_builds_image = any(
        _builds_image(step, justfile) for parsed in ci for job in parsed.workflow.jobs.values() for step in job.steps
    )
    for path, workflow, _ in parsed_workflows:
        for name, job in workflow.jobs.items():
            if job.uses in ci_calls or any(_reaches_precommit(step.run, justfile) for step in job.steps):
                found.append(
                    workflows.Problem(
                        path,
                        f"job {name!r} runs `just precommit` again; run `just verify-release-tested <tag>`, which"
                        " proves CI passed this code",
                    )
                )
                continue
            for step in job.steps:
                found += [
                    workflows.Problem(path, f"job {name!r} runs `{check}`, which `just precommit` does not")
                    for check in sorted(_reached_checks(step.run, justfile) - gate_checks)
                ]
                if not ci_builds_image and _builds_image(step, justfile):
                    found.append(workflows.Problem(path, f"job {name!r} builds a Docker image no CI workflow builds"))
    return found


def problems(parsed_workflows: list[workflows.Parsed], justfile: just_dump.Dump) -> list[workflows.Problem]:
    """What, across the repo's workflows, is checked outside `just precommit` or more than once."""
    ci = [parsed for parsed in parsed_workflows if _is_ci(parsed.workflow)]
    others = [parsed for parsed in parsed_workflows if parsed not in ci]
    return [*ci_problems(ci, justfile), *release_problems(others, ci, justfile)]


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
    print("ok    workflows check only what precommit does, and a release only once")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", type=pathlib.Path, default=pathlib.Path(), help="repo root (default: .)")
    return run(parser.parse_args().root)


if __name__ == "__main__":
    sys.exit(main())
