# Fleet-managed copy of fleet payload/core/just_dump.py. Do not edit it here:
#      edit it there, then run `just sync` in fleet.
"""A repo's justfile, as `just` itself parses it, for the checks that judge what its recipes run.

A library for the checks in `.fleet/`, so each reads a recipe the same way.
"""

from __future__ import annotations

import re
import subprocess
from typing import TYPE_CHECKING

import pydantic

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Iterator

_VARIABLE = "variable"
_CONTINUATION = re.compile(r"\\\n\s*")
# A shebang is not a comment: `#!/usr/bin/env -S uv run --script` runs uv.
_COMMENT = re.compile(r"^\s*#(?!!).*$", re.MULTILINE)
# A message naming a command does not run it, unless it substitutes the command's output.
_MESSAGE = re.compile(r"""\b(?:echo|printf)\s+(?:"[^"$`]*"|'[^']*')""")
_JUST_CALL = re.compile(r"(?<![\w./-])just[ \t]+(?P<words>[^;&|()\n]*)")


class JustError(Exception):
    """`just` could not parse the justfile."""


class _Model(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(extra="ignore")


class Dependency(_Model):
    recipe: str


class Recipe(_Model):
    # Each body line is a list of fragments: literal text, or a `{{...}}` interpolation
    # given as a nested expression tree.
    body: list[list[str | list[pydantic.JsonValue]]]
    dependencies: list[Dependency]
    priors: int  # how many of `dependencies` run before the body; the rest follow `&&`
    parameters: list[pydantic.JsonValue] = []


class Alias(_Model):
    target: str


class Assignment(_Model):
    value: pydantic.JsonValue


class Dump(_Model):
    recipes: dict[str, Recipe]
    aliases: dict[str, Alias] = {}
    assignments: dict[str, Assignment] = {}

    def body_text(self, recipe: Recipe) -> str:
        """`recipe`'s body, with each interpolation replaced by the literal text in it and in the variables it names."""
        return "\n".join(
            "".join(
                fragment if isinstance(fragment, str) else self._literals(fragment, frozenset()) for fragment in line
            )
            for line in recipe.body
        )

    def _literals(self, expression: pydantic.JsonValue, seen: frozenset[str]) -> str:
        if isinstance(expression, str):
            return expression
        if not isinstance(expression, list):
            return ""
        match expression:
            case [str(kind), str(name)] if kind == _VARIABLE:
                if name in seen or name not in self.assignments:
                    return ""
                return self._literals(self.assignments[name].value, seen | {name})
        # An operation is its name, then its operands.
        operands = expression[1:] if expression and isinstance(expression[0], str) else expression
        return "".join(self._literals(operand, seen) for operand in operands)


def dump_justfile(justfile: pathlib.Path) -> str:
    """`justfile` as `just` parses it, in its JSON dump format. Raises `JustError` when it cannot."""
    result = subprocess.run(
        ["just", "--justfile", str(justfile), "--dump", "--dump-format", "json"],
        capture_output=True,
        # just writes UTF-8 everywhere; Windows would otherwise decode it in its own code page.
        encoding="utf-8",
        check=False,
    )
    if result.returncode != 0:
        message = f"just cannot parse {justfile}: {result.stderr.strip()}"
        raise JustError(message)
    return result.stdout


def read(justfile: pathlib.Path) -> Dump:
    """`justfile`'s recipes, aliases and variables. Raises `JustError` when `just` cannot parse it."""
    return Dump.model_validate_json(dump_justfile(justfile))


def commands(script: str) -> str:
    """`script` without its comments and messages, each command on one line."""
    return _MESSAGE.sub("", _COMMENT.sub("", _CONTINUATION.sub(" ", script)))


def called(script: str, justfile: Dump) -> Iterator[str]:
    """The recipes `script` runs with `just`. Words after a recipe that takes parameters are its arguments."""
    for call in _JUST_CALL.finditer(commands(script)):
        for word in call["words"].split():
            alias = justfile.aliases.get(word)
            name = alias.target if alias else word
            if name in justfile.recipes:
                yield name
                if justfile.recipes[name].parameters:
                    break


def reached_recipes(names: Iterator[str] | list[str], justfile: Dump) -> list[str]:
    """`names` and every recipe they run, by dependency or by `just` call, to any depth."""
    reached: list[str] = []
    pending = list(names)
    while pending:
        name = pending.pop(0)
        if name in reached or name not in justfile.recipes:
            continue
        reached.append(name)
        recipe = justfile.recipes[name]
        pending += [dependency.recipe for dependency in recipe.dependencies]
        pending += called(justfile.body_text(recipe), justfile)
    return reached


def reached_commands(script: str, justfile: Dump) -> Iterator[str]:
    """The commands of `script`, then of each recipe it reaches."""
    yield commands(script)
    for name in reached_recipes(called(script, justfile), justfile):
        yield commands(justfile.body_text(justfile.recipes[name]))
