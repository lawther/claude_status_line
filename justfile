# BEGIN FLEET RECIPES (CORE)
# Generated from fleet payload/core/recipes.just. Do not edit inside this block:
#      edit it there, then run `just sync` in fleet.

# List available recipes
default:
    @just --list

# Fail if a file, block or hook registration the fleet manages here has changed since sync
# wrote it. Reads only this repo, so it runs the same in the git hook and in CI.
check-fleet:
    @uv run --script .fleet/core/check_integrity.py

# sync writes the gate list into the next line, so it differs between repos. This repo's own
# precommit depends on it, so a check added to a family reaches the gate of every repo that
# carries the family with the next sync.
#
# Run every check the fleet requires of this repo: the integrity check and each family's gate.
precommit-fleet: check-fleet fleet-gate-core fleet-gate-rules fleet-gate-git-hooks fleet-gate-github

# Fail if the repo's precommit skips precommit-fleet or lint, or its fleet.toml is invalid.
fleet-gate-core:
    @uv run --script .fleet/core/check_recipes_wired.py
    @uv run --script .fleet/core/fleet_config.py

# END FLEET RECIPES (CORE)

set windows-shell := ["bash", "-c"]

bin_ext := if os() == "windows" { ".exe" } else { "" }

# The shared recipes (synced from fleet) call this rather than spelling a runner.
uv_run := "uv run"

bold    := `tput bold 2>/dev/null || true`
green   := `tput setaf 2 2>/dev/null || true`
red     := `tput setaf 1 2>/dev/null || true`
reset   := `tput sgr0 2>/dev/null || true`

success := bold + green + "✔︎ "
err     := bold + red + "❌ "

build: lint
    cargo build

build-release: lint
    cargo build --release

install: build-release
    target/release/claude_status_line{{bin_ext}} --install

# Point the statusLine config at this dev build for quick local testing.
dev-install: build-release
    target/release/claude_status_line{{bin_ext}} --install --link
    @echo "{{success}}statusLine now points at target/release/claude_status_line{{bin_ext}}{{reset}}"

# Restore the statusLine config to the Homebrew-installed binary.
dev-reset:
    claude_status_line --install --link
    @echo "{{success}}statusLine restored to the Homebrew-installed binary{{reset}}"

lint:
    cargo fmt
    cargo clippy --all-targets -- -D warnings

test:
    cargo test

# One-time setup so cache-expiry alarms can actually show a notification.
# terminal-notifier needs to be launched via `open` once so macOS registers
# it with Launch Services and Notification Center; otherwise permission
# requests never appear and notifications are silently dropped.
setup-cache-alarm:
    brew install terminal-notifier
    open "$(brew --prefix terminal-notifier)/terminal-notifier.app"
    @echo "{{success}}terminal-notifier installed and registered — check System Settings > Notifications if prompts don't appear{{reset}}"

precommit: precommit-fleet
    #!/usr/bin/env bash
    set -euo pipefail
    tmpfile=$(mktemp)
    staged_list=$(mktemp)
    trap 'rm -f "$tmpfile" "$staged_list"' EXIT
    status=0
    git diff --cached --name-only -z --diff-filter=d > "$staged_list"
    # An && chain, not `set -e` in a subshell: set -e is ignored in a command run on the left of ||.
    {
        just lint &&
            xargs -r -0 git add < "$staged_list" &&
            just test
    } > "$tmpfile" 2>&1 || status=$?
    if [ $status -ne 0 ]; then
        cat "$tmpfile"
        exit $status
    fi
    echo "{{success}}All pre-commit checks passed{{reset}}"

# BEGIN FLEET RECIPES (SCRIPTS)
# Generated from fleet payload/scripts/recipes.just. Do not edit inside this block:
#      edit it there, then run `just sync` in fleet.

# Analyse project source files to evaluate AI agent readiness
analyse-ai-readiness *args:
    @{{uv_run}} .fleet/scripts/analyse_ai_readiness.py {{args}}

# Check source file size thresholds for AI agent readiness (fails if threshold breached)
check-ai-readiness *args:
    @{{uv_run}} .fleet/scripts/analyse_ai_readiness.py --fail-on {{args}}

# END FLEET RECIPES (SCRIPTS)

# BEGIN FLEET RECIPES (GIT_HOOKS)
# Generated from fleet payload/git_hooks/recipes.just. Do not edit inside this block:
#      edit it there, then run `just sync` in fleet.

# Sets this repo's own local git config to prefer linear history, overriding whatever
# a clone's global config says. `pull.rebase` and `merge.ff` live in .git/config, which
# git deliberately never lets a repo commit -- so this is the one-off `setup-git-hooks`
# already asks a fresh clone to run, not something a sync can write for you. Actual
# enforcement (for a clone that skips this, or whose global config wins some other way)
# is the `pre-merge-commit` and `pre-push` hooks in .fleet/git_hooks/, which reject merge
# commits regardless of what these two settings say.
setup-linear-history:
    @git config pull.rebase true
    @git config merge.ff only
    @echo "Linear history preferences set for this clone"

# Refuses rather than clobbers. git reads exactly one hooks directory, so silently
# overwriting core.hooksPath disables whatever was there -- which is precisely how four
# repos lost their beads integration without a word (ar-x4l). `bd init` does exactly
# this, so the refusal is needed; `check-git-hooks-active` is what reports it if bd wins the
# race anyway. An unset value and the legacy `.githooks` are both safe to replace; see
# `_git-hooks-path-kind` for how a value is judged.
#
# Point git at .fleet/git_hooks/, so `just precommit` runs before each commit here.
setup-git-hooks:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ "$(just _git-hooks-path-kind)" = foreign ]; then
        echo "core.hooksPath is already $(git config core.hooksPath) -- refusing to overwrite it." >&2
        echo "git reads one hooks directory only; merge the two before setting this." >&2
        exit 1
    fi
    git config core.hooksPath .fleet/git_hooks
    echo "Git hooks set up"

# Only reads git config while the value is already right. Every agent worktree of a repo
# shares one .git/config, and agents commit in parallel, so a gate that rewrote the value on
# each run would contend for the config lock.
#
# Fail unless git runs .fleet/git_hooks/ here, pointing it there first if nothing else holds it.
fleet-gate-git-hooks:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ "$(just _git-hooks-path-kind)" != current ]; then
        echo "Git hooks not configured -- installing now..."
        just setup-git-hooks
    fi

# A value is judged by the directory it names, not by its spelling. Creating a Claude Code
# worktree rewrites a relative core.hooksPath in the shared .git/config to an absolute path
# into the main checkout, so inside a linked worktree a path naming the main checkout's
# directory counts the same as one naming this worktree's own.
#
# Print how core.hooksPath stands here: current, replaceable (unset or .githooks) or foreign.
_git-hooks-path-kind:
    #!/usr/bin/env bash
    set -euo pipefail
    current=$(git config core.hooksPath || true)
    if [ -z "$current" ]; then
        echo replaceable
        exit 0
    fi
    here=$(git rev-parse --show-toplevel)
    main=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")
    case "$current" in
        /*) named="$current" ;;
        *) named="$here/$current" ;;
    esac
    named=$(cd "$named" 2>/dev/null && pwd -P || echo "${named%/}")
    for root in "$here" "$main"; do
        root=$(cd "$root" && pwd -P)
        if [ "$named" = "$root/.fleet/git_hooks" ]; then
            echo current
            exit 0
        fi
        if [ "$named" = "$root/.githooks" ]; then
            echo replaceable
            exit 0
        fi
    done
    echo foreign

# END FLEET RECIPES (GIT_HOOKS)

# BEGIN FLEET RECIPES (GITHUB)
# Generated from fleet payload/github/recipes.just. Do not edit inside this block:
#      edit it there, then run `just sync` in fleet.

# zizmor's version is fleet's locked one, stamped in by the sync, so update-deps there
# upgrades it fleet-wide. --offline keeps the audit reproducible and token-free in the git hook;
# Dependabot alerts report known-vulnerable actions instead, and update-deps lists each one. zizmor
# exits 3 when it collects no input, which is a repo with no workflows or composite actions. Its
# output is shown only when it fails: it counts suppressed findings even when clean.
#
# Audit this repo's GitHub Actions workflows and composite actions with zizmor.
lint-workflows:
    #!/usr/bin/env bash
    set -uo pipefail
    status=0
    output=$(uvx zizmor@1.33.1 --quiet --offline . 2>&1) || status=$?
    if [ "$status" -eq 3 ]; then
        echo "✔︎ GitHub Actions lint (nothing to audit)"
        exit 0
    fi
    if [ "$status" -ne 0 ]; then
        printf '%s\n' "$output" >&2
        exit "$status"
    fi
    echo "✔︎ GitHub Actions lint"

# Every release runs this first, because nothing stops merging a release
# PR whose CI is red or never ran, or after main has moved on. It passes when a successful run of ci.yml
# has the same tree, so exactly the same files, as the tag's commit. It looks through the newest 100
# successful runs, one page and GitHub's maximum. Needs GH_TOKEN with actions: read, and a checkout, from
# which gh fills in {owner} and {repo}.
#
# Refuse to ship a release whose exact code CI has not passed.
verify-release-tested tag:
    #!/usr/bin/env bash
    set -euo pipefail
    tag_tree=$(gh api "repos/{owner}/{repo}/commits/{{ tag }}" --jq .commit.tree.sha)
    tested=$(gh api "repos/{owner}/{repo}/actions/workflows/ci.yml/runs?status=success&per_page=100" \
        --jq "[.workflow_runs[] | select(.head_commit.tree_id == \"${tag_tree}\") | .html_url] | first // empty")
    if [[ -z "${tested}" ]]; then
        echo "❌ No successful CI run tested {{ tag }}'s exact code (tree ${tag_tree})." >&2
        echo "   Run CI on the tag: gh workflow run ci.yml --ref {{ tag }}" >&2
        echo "   Once it is green, re-run this release's failed job." >&2
        exit 1
    fi
    echo "✔︎ {{ tag }}'s code passed CI: ${tested}"

# Fail if a workflow fails zizmor, an action is not pinned to a commit SHA, a job runs uv without
# installing it, a release can ship code the gate has not passed, a workflow checks something precommit
# does not or checks a release twice, a step reads a variable its Windows shell does not, CI starts at
# times the repo's visibility does not allow, or the repo tracks a dependabot.yml.
fleet-gate-github: lint-workflows
    @uv run --script .fleet/github/check_actions_pinned.py
    @uv run --script .fleet/github/check_ci_has_uv.py
    @uv run --script .fleet/github/check_ci_triggers.py
    @uv run --script .fleet/github/check_no_dependabot.py
    @uv run --script .fleet/github/check_release_gated.py
    @uv run --script .fleet/github/check_validated_once.py
    @uv run --script .fleet/github/check_windows_shell.py

# END FLEET RECIPES (GITHUB)

# BEGIN FLEET RECIPES (RULES)
# Generated from fleet payload/rules/recipes.just. Do not edit inside this block:
#      edit it there, then run `just sync` in fleet.

# Fail if a generated Beads integration block has reappeared in the repo's root markdown.
fleet-gate-rules:
    @uv run --script .fleet/rules/check_beads_block.py

# END FLEET RECIPES (RULES)
