set allow-duplicate-recipes
import '.blueprint/base.just'
import '.blueprint/python.just'
import '.blueprint/shell.just'

set shell := ["bash", "-euo", "pipefail", "-c"]

# Install the locked environment.
install:
    uv sync --frozen

# The CLI from this checkout: just ogy check --rev .
[positional-arguments]
ogy *args:
    uv run --frozen --no-sync python -I -m ogy "$@"

# Run the tests, then write built lines from their JUnit report with `ogy stamp --report` (src/ogy/stamping.py): any runner's report
# works the same. The old report goes first, so a run that dies cannot stamp a stale one; a red run still stamps (a failed proof
# deletes its line) and the exit status is the tests'.
[positional-arguments]
stamp *args:
    #!/usr/bin/env bash
    set -uo pipefail
    report=.ogy-report.xml
    rm -f "$report"
    uv run --frozen --no-sync pytest --junitxml="$report" "$@"
    tests=$?
    if [ -f "$report" ]; then
        uv run --frozen --no-sync python -I -m ogy stamp --report "$report"
        stamped=$?
    else
        echo "stamp: pytest wrote no report (it did not start); nothing stamped" >&2
        stamped=2
    fi
    rm -f "$report"
    if [ "$tests" -ne 0 ]; then exit "$tests"; fi
    exit "$stamped"

# Sync bd from `ogy work --tracker` (tools/ogy_beads.py): shows the plan; --apply writes it. Reads the work left from HEAD.
[positional-arguments]
beads *args:
    uv run --frozen --no-sync python -I tools/ogy_beads.py "$@"

# Import edges (import-linter contracts in pyproject.toml): the MCP libraries stay in the server module, the layers point one way, no cycles.
[group('gate')]
arch:
    uv run lint-imports

# Every tracked shell script passes shellcheck at its default severity (same behaviour as .blueprint/shell.just).
[group('gate')]
scripts scope="changed":
    #!/usr/bin/env bash
    set -euo pipefail
    command -v shellcheck >/dev/null || { echo "scripts: shellcheck is not installed -- run just tools" >&2; exit 2; }
    list=$(mktemp); trap 'rm -f "$list"' EXIT
    uv run python -m any_gate changed --scope {{ scope }} --config .shellcheckrc '*.sh' > "$list"
    [ -s "$list" ] || { echo "skipped scripts: no shell script changed"; exit 0; }
    xargs -0 shellcheck < "$list"

# Shell formatting: shfmt -d over every tracked script (style in .editorconfig); a diff and exit 1 when unformatted.
[group('gate')]
shfmt:
    #!/usr/bin/env bash
    set -euo pipefail
    command -v shfmt >/dev/null || { echo "shfmt: not installed -- run just tools" >&2; exit 2; }
    git ls-files -z '*.sh' | xargs -0 -r shfmt -d

# Shell tests: bats over tests/shell, scripts run in a temporary folder with their external binaries stubbed.
[group('gate')]
shell-test:
    #!/usr/bin/env bash
    set -euo pipefail
    command -v bats >/dev/null || { echo "shell-test: bats is not installed -- run just tools" >&2; exit 2; }
    bats tests/shell

# The knowledge base, through `ogy hook` (src/ogy/hooks.py), which runs the landing checks (an unfinished layer, a word nobody
# agreed) only on a land: in a push (prek's variables name its first ref), when the remote ref is the land branch (`land` in
# ogy.yml); else when the branch checked out is. An ordinary branch gets the plain `ogy check`. The hooks `ogy init` writes call the same entry point.
[group('gate')]
kb:
    #!/usr/bin/env bash
    set -euo pipefail
    ogy=(uv run --frozen --no-sync python -I -m ogy)
    if [ -n "${PRE_COMMIT_REMOTE_BRANCH:-}" ]; then
        printf '%s %s %s %s\n' "$PRE_COMMIT_LOCAL_BRANCH" "$PRE_COMMIT_TO_REF" "$PRE_COMMIT_REMOTE_BRANCH" "${PRE_COMMIT_FROM_REF:-0}" | "${ogy[@]}" hook pre-push
    else
        "${ogy[@]}" hook gate
    fi

# The gate's one extension point (see .blueprint/base.just).
[private]
check-extra: arch shfmt shell-test kb ui-typecheck ui-lint ui-test ui-knip ui-arch ui-typos ui-build-check

# The TypeScript front end in ui/ (pnpm, versions pinned in mise.toml and ui/package.json). It is built into
# src/ogy/web/static/ and committed.
[group('ui')]
ui-install:
    #!/usr/bin/env bash
    set -euo pipefail
    command -v pnpm >/dev/null || { echo "ui-install: pnpm is not installed -- run mise install" >&2; exit 2; }
    pnpm --dir ui install --frozen-lockfile

# Every ui recipe below needs the installed dependencies; a missing node_modules is an instruction, not a crash.
[private]
ui-ready:
    #!/usr/bin/env bash
    set -euo pipefail
    command -v pnpm >/dev/null || { echo "ui: pnpm is not installed -- run mise install" >&2; exit 2; }
    [ -d ui/node_modules ] || { echo "ui: dependencies missing -- run just ui-install" >&2; exit 2; }

# Build into src/ogy/web/static/ (commit the result).
[group('ui')]
ui-build: ui-ready
    pnpm --dir ui exec vite build

# Rebuild into a temporary folder and compare with the committed build; a stale build is a gate failure.
[group('gate')]
ui-build-check: ui-ready
    #!/usr/bin/env bash
    set -euo pipefail
    built=$(mktemp -d); trap 'rm -rf "$built"' EXIT
    pnpm --dir ui exec vite build --outDir "$built" --emptyOutDir --logLevel error
    diff -r "$built" src/ogy/web/static >/dev/null || { echo "ui-build-check: stale build -- run just ui-build" >&2; exit 1; }

# Unit tests (vitest, node environment) with the coverage floor in ui/vite.config.ts (a floor only rises).
[group('gate')]
ui-test: ui-ready
    pnpm --dir ui exec vitest run --coverage

# Unused and missing dependencies, unused exports (knip, ui/knip.json).
[group('gate')]
ui-knip: ui-ready
    pnpm --dir ui exec knip

# Layer edges, no cycles, no orphans (dependency-cruiser, ui/.dependency-cruiser.cjs).
[group('gate')]
ui-arch: ui-ready
    pnpm --dir ui exec depcruise src --config .dependency-cruiser.cjs

# Typos in ui/ (typos, pinned in mise.toml; ui/typos.toml holds the domain terms).
[group('gate')]
ui-typos:
    #!/usr/bin/env bash
    set -euo pipefail
    command -v typos >/dev/null || { echo "ui-typos: typos is not installed -- run mise install" >&2; exit 2; }
    cd ui && typos

# Type check (tsc --noEmit, strict).
[group('gate')]
ui-typecheck: ui-ready
    pnpm --dir ui exec tsc --noEmit

# Lint and format check with the repo's pinned biome (ui/biome.json extends the root one).
[group('gate')]
ui-lint:
    #!/usr/bin/env bash
    set -euo pipefail
    command -v biome >/dev/null || { echo "ui-lint: biome is not installed -- run mise install" >&2; exit 2; }
    cd ui && biome ci .

# The release gate: `check`, then every test with the coverage floor (`fail_under` in pyproject.toml).
[group('gate')]
check-all: check
    uv run pytest --cov
