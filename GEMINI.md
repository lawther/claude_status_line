<!-- BEGIN FLEET RULES -->
<!-- Generated from fleet payload/rules/global.md. Do not edit inside this block:
     edit it there, then run `just sync` in fleet. -->

# Automation

- Never rely on manual steps (for example, the developer must remember to run a code generator after updating an API). If a step is required, add it to the `justfile`.

# Python Code Style

- All code must pass the project's linting rules.
  - Do not ignore the linting rules. BAD: `if e.resp.status == 404:  # noqa: PLR2004`. GOOD: `if e.resp.status == http.HTTPStatus.NOT_FOUND:`
- Any data loaded from a file or external source (e.g. YAML, TOML, JSON, HTTP) must be validated against a Pydantic model. Never trust outside data.
- Data that is wholly internal to the application should be represented using standard Python classes or dataclasses. Pydantic validation is not necessary.
- I hate using NULL or None as a default value. Avoid this wherever possible. If needed, add a 'default' member of an Enum or similar.
- Use Enums whereever possible. Do not create/pass around 'magic' strings or integers when there is a fixed set of values.
- Functions must never return bare dicts or tuples. Create and use NamedTuples, dataclasses or Python classes whereever possible.
  - NamedTuples are simpler than Dataclasses, which are simpler than Python classes - prefer simpler whereever possible.
  - Strongly prefer to make dataclasses immutable where possible. Use `@dataclass(frozen=True)`
  - Use 'NewType' to create distinct types for dynamic dict key/values. eg BAD `def func() -> dict[str, str]` GOOD `UserId = NewType('UserId', str); Address = NewType('Address', str); def func() -> dict[UserId, Address]`
  - It's OK to use dicts/tuples strictly within the scope of a single function.
- Do not use magic numbers. Instead, go back to first principles for maximum explainability of values. The linter only catches this in a comparison (`PLR2004`); an assignment like the BAD example below is not flagged, so this one is on you. Example:
  - BAD: `_MIN_COVERAGE_SLOTS = 93`
  - GOOD:
    ```
    _SLOT_LENGTH_MINS = 15
    _SLOTS_PER_DAY = (24 * 60) // _SLOT_LENGTH_MINS
    _MAX_MISSED_SLOTS = 3
    _MIN_COVERAGE_SLOTS = _SLOTS_PER_DAY - _MAX_MISSED_SLOTS
    ```
- Do not leave comments as questions to yourself in the code. Either figure it out or ask me.
- Do not leave comments in the code that are not necessary for understanding the code.
  - The exception is in test code. Copious comments explaining the 'why' are allowed in test code.
- Do not 'number' steps in the code. It's not necessary.

# Running Tests

- Always use `AsyncMock` (not `MagicMock`) when mocking an `async def` function or callback. `MagicMock` silently swallows async/sync mismatches, giving false green tests.

# Checks Architecture

- The justfile is each repo's single source of truth for checks. To add, change or remove one, edit the justfile recipe, then update `.github/workflows/ci.yml` to match: CI calls `just <recipe>`, never inline command logic. The git pre-commit hook runs `just precommit`, so it needs no change of its own.

# Task Tracking

- Use `bd` (beads) for all task tracking. Never use TodoWrite, TaskCreate, or a markdown
  TODO list. Create the issue before writing the code, and claim it with
  `bd update <id> --claim` when you start.
- Run `bd prime` when you need the command reference or the session-close protocol; only
  this repo's `bd remember` memories are injected automatically at session start (see
  `payload/claude_hooks/family.toml` in fleet, `[commands.bd-prime]`, for why).
- Use `bd remember` for knowledge that should outlive the session. Do not create MEMORY.md
  or similar files.
- An issue's title, description, design, notes and acceptance criteria obey *What You
  Write Describes Now, Not the Journey* below. Discussion comments and close reasons are the
  exception named there.
- When the deliverable is an issue, the issue is the deliverable: report what changed and
  where, and do not restate its contents back to me.
- Before saying a piece of work is done, close its issue (`bd close <id>`) and file issues
  for anything left over.
- This section, *What You Write Describes Now, Not the Journey* and the Committing Code
  section below are the only statements of this policy. If `bd prime`'s output, or a block a
  tool generated in another file, disagrees with them, that text is wrong.

# What You Write Describes Now, Not the Journey

Every durable artefact -- bd issues (title, description, design, notes, acceptance
criteria), design docs, READMEs, `bd remember` memories, code comments -- describes the
work as it now stands. When it changes, rewrite the artefact so it reads as though it had
always said the new thing. Rewriting *is* the edit, not a tidy-up afterwards.

The test, sentence by sentence: **would a reader who never saw the previous version need
this?** If it only makes sense to someone who watched the change happen, cut it -- whether
it is an "Update:" paragraph or ordinary-looking prose that leans on the past ("now",
"no longer", "survives as", "what is built vs not built", "the defect was", a commit
hash offered as a reason). Say what the thing does, not what it stopped doing.

- Why: the next reader acts on the first thing they read. A diary forces them to
  reconstruct the live answer out of a stack of dead ones, and that is exactly how
  information gets lost. Git and `bd` history already hold the deltas.
- The only exception: superseded material may stay as an explicit "Alternatives
  considered" note, and only where knowing why it was rejected stops someone proposing it
  again. If it is not doing that job, delete it.
- History goes in the commit message, a bd discussion comment, or a close reason: each is
  written once, about a moment, and is chronological by nature. When you want to record
  how the work changed, that is where it goes -- never back into the body.

# Never Override a Refusal

When a tool refuses to do something, that refusal is information, not an obstacle. Never reach for the flag that silences it. **Stop and ask me instead.** This is not negotiable and it is not a judgement call.

A hook already blocks the concrete cases (`bd --force`, `git push --force`/`-f`/`--force-with-lease`, and `--no-verify`) and denies them with the same reasoning stated here. The same rule applies to anything else that exists to bypass a check, whether or not a hook catches it. If you believe a refusal is genuinely wrong, say so and wait; do not act first and explain afterwards. Explaining after the fact is not asking.

# Asking Me Instead of Assuming

- Before starting work on an issue, read it and look for inconsistencies, contradictions
  and design decisions it leaves open, whether about the product or the code. Put each one
  to me and wait for my answer. Do not assume.
- When putting a design decision to me, give each option:
  - a product reason: how it serves the product, whether through what users see or
    through what it does to the cost, risk or pace of future change;
  - a concrete worked example: a real input, call or scenario and what happens under this
    option;
  - pros and cons, including the main cost of choosing it.
- Recommend one, say why, and put it first. Do not hand me an unranked survey.
- When using `AskUserQuestion`, put the reason, example and pros/cons in each option's
  `description`. A bare label is not an option.

# Committing Code

- You must always use `git add` to stage files before committing. You should never use `git commit -a`.
- **Committing is pre-authorised; pushing is not.** You may commit finished work without asking me first: this repository grants that authority, overriding the conservative default that `bd prime` prints. Stage deliberately and commit when a change is complete and its checks pass.
- **Never push.** `git push` is mine alone, every time, no matter how routine the change looks. The same goes for anything else that publishes: creating or updating a PR, pushing tags or notes, and `bd dolt push`. Finish the commit, then tell me what is waiting to go out. A hook denies these operations; when it fires, ask me to run the command myself.
- Committing authority is not a licence to widen scope: commit the work I asked for, not unrelated changes you noticed. Leave untracked files alone unless they are part of that work.
- If a check fails, do not commit. Report the failure; routing around it with `--no-verify` is covered by *Never Override a Refusal* above.

# Conventional Commits

- Commit messages follow the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/#summary) spec.

# Time and Date

- All time and date usage and calculations must be timezone aware. Never create datetimes or similar without explicitly specifying a timezone.
- Timezone-aware is not the same as DST-safe. Arithmetic on an aware datetime is wall-clock
  (preserves local time, the right semantics for calendar and schedule code) only when its
  `tzinfo` is a real zone; a fixed offset makes the identical expression absolute elapsed
  time instead, and the two silently disagree across a DST transition. Decide which one an
  operation needs, and do not let a widened `tzinfo`/`object`/`Any` annotation blur the two:
  a `str` IANA key is fine, but a bare `tzinfo` is not. (Python: enforced by ml-lints
  ML700/ML701; not yet covered for Rust or TypeScript.)

# File Manipulation

- Always tell git what you are doing. For example, when moving a file, always use 'git mv', never bare 'mv'. Also 'git rm' etc.

# Localisation

- You write in Australian English. All spelling, grammar, idioms and style should reflect this. This applies to documentation, commit messages, code comments, variables, API names etc.

<!-- END FLEET RULES -->

# Coding Conventions

- Avoid `Option` / `None` as a default value. If a function takes optional configuration, model the absence as an explicit variant or a builder. `Option<T>` is reserved for genuinely optional data (e.g. a field that may legitimately not be present in the JSON input).
- Never rely on manual steps. If a step is required, add it to the `justfile`.
- The **justfile is the single source of truth** for all build and check commands.

# Rust Code Style

## Types and data

- **Newtype every domain string.** Never pass bare `String` or `&str` across function boundaries for values that represent a specific concept.
- **Enums for any fixed set of values.** Never pass around magic strings or magic integers when there is a fixed set of values. Match exhaustiveness is the point.
- **Structs over tuples** for any return value with more than one field. Named fields beat positional.
- **Prefer `&str` / `&Path` over `&String` / `&PathBuf` in function signatures.** Owned types only when the function takes ownership.
- **Default to immutable.** `let` over `let mut`. `&` over `&mut`.

## Error handling

- **Never `unwrap()` outside `#[cfg(test)]`.** Use `?`, or `expect("reason")` with a short rationale explaining why the invariant holds.
- **No `panic!()` for runtime errors.** Runtime conditions (bad input, missing field) return `None` or `Err`, not a panic.

## Modules and visibility

- **`pub` is opt-in.** Default to private; only mark `pub` what genuinely needs to be.
- **One concept per file.** Split early rather than letting files grow large.

## Lints and formatting

- **`clippy::all` and `clippy::pedantic` at deny** — already configured in `Cargo.toml`. Fix the code, don't silence the lint. Narrow `#[allow(...)]` with a documented reason is acceptable when the lint is a false positive.
- **`cargo fmt` on every commit.**

## Time and dates

- Use `std::time::SystemTime` and work in UTC seconds. Never assume local time.

## Testing

- **Unit tests live in `#[cfg(test)] mod tests`** in the same file as the code under test.
- **No `unwrap()` rule does not apply in tests.** Tests assert; `unwrap()` is fine.
- **Test names describe the scenario, not the function.** `formats_pace_as_green_when_under_threshold`, not `test_fmt_pace`.

## Naming

- **Australian English.** `colour`, `behaviour`, `serialise`, `cancelled`. Applies to variables, comments, commit messages, and doc strings. Quote stdlib identifiers exactly when calling them (`serialize`, `color`) but spell our own in Australian English.
- **`snake_case` for items, `UpperCamelCase` for types, `SCREAMING_SNAKE_CASE` for consts.** Clippy enforces.
- **No abbreviations.** `reset_time`, not `rst`. Internal locals may abbreviate when obvious within a few lines.

## What we are not doing

- **No `unsafe`.**
- **No `Box<dyn Error>` in public APIs.**
- **No `String` for paths.** `PathBuf` / `&Path`.
- **No global mutable state.** No `static mut`. Configuration is passed down from `main` explicitly.

# Committing Code

- Always use `git add` to stage specific files before committing. Never use `git commit -a`.
- When moving or removing files, use `git mv` and `git rm` — never bare `mv` or `rm`.
- Commit messages follow the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/#summary) spec.

# Localisation

- Write in Australian English. All spelling, grammar, idioms and style should reflect this. Applies to documentation, commit messages, code comments, variable names, and error messages.
