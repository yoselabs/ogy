import '.config/blueprint/guards.just'

import '.config/blueprint/node.just'

set allow-duplicate-recipes
import '.config/blueprint/base.just'
import '.config/blueprint/python.just'
import '.config/blueprint/shell.just'

set shell := ["bash", "-euo", "pipefail", "-c"]

# One gate at a time on the box: gate-runner's gate slots are a flock under ~/.cache/gate-leases that every worktree shares, a waiting gate
# names the holder and since when, and the kernel frees a killed holder's slot. Its default is 5 gates at once; this is the one place the
# repo lowers it (override per run: GATE_SLOTS=2 just check).
export GATE_SLOTS := env("GATE_SLOTS", "1")

# Install the locked environment.
install:
    uv sync --frozen

# The CLI from this checkout: just ogy check --rev .
[positional-arguments]
ogy *args:
    uv run --frozen --no-sync python -I -m ogy "$@"

# The independent, read-only v3 checker.
[positional-arguments]
ogy3 *args:
    uv run --frozen --no-sync python -I -m ogy.v3 "$@"

# Separate pytest CPU and wall time from time waiting for the gate's test slot.
[positional-arguments]
gate-times *args:
    uv run --frozen --no-sync python -I tools/gate_times.py "$@"

# Attribute every leftover from a whole gate run in a fresh private temp directory.
[group('gate')]
[script]
check-private-tmp:
    private_tmp=$(mktemp -d)
    trap 'rm -rf -- "${private_tmp:?}"' EXIT
    gate_status=0
    TMPDIR="$private_tmp" just check || gate_status=$?
    leftovers_status=0
    uv run --frozen --no-sync python -I tools/temp_leftovers.py "$private_tmp" || leftovers_status=$?
    if [ "$gate_status" -ne 0 ]; then exit "$gate_status"; fi
    exit "$leftovers_status"

# Run the tests, then write built lines from their JUnit report with `ogy stamp --report` (src/ogy/stamping.py): any runner's report
# works the same. The old report goes first, so a run that dies cannot stamp a stale one; a red run still stamps (a failed proof
# deletes its line) and the exit status is the tests'.
[positional-arguments]
[script]
stamp *args:
    set +e  # a red test run must still reach the stamp below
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

# Sync the tracker (bd today) from `ogy work --tracker` through shelf's any-tracker (tools/ogy_beads.py): shows the plan; --apply writes it, from main's tip only.
[positional-arguments]
tasks *args:
    uv run --frozen --no-sync python -I tools/ogy_beads.py "$@"

# List importers of a v1 module or a numbered retirement Order step; --none-ok gates removal.
[positional-arguments]
v1-importers target *args:
    uv run --frozen --no-sync python -I tools/v1_importers.py "$@"

# Shell formatting: shfmt -d over every tracked script (style in .editorconfig); a diff and exit 1 when unformatted.
[group('gate')]
[script]
shfmt:
    command -v shfmt >/dev/null || { echo "shfmt: not installed -- run just tools" >&2; exit 2; }
    git ls-files -z '*.sh' | xargs -0 -r shfmt -d

# Shell tests: bats over tests/shell, scripts run in a temporary folder with their external binaries stubbed.
[group('gate')]
[script]
shell-test:
    command -v bats >/dev/null || { echo "shell-test: bats is not installed -- run just tools" >&2; exit 2; }
    bats tests/shell

# The knowledge base, through `ogy hook` (src/ogy/hooks.py), which runs the landing checks (an unfinished layer, a word nobody
# agreed) only on a land: in a push (prek's variables name its first ref), when the remote ref is the land branch (`land` in
# ogy.yml); else when the branch checked out is. An ordinary branch gets the plain `ogy check`. The hooks `ogy init` writes call the same entry point.
[group('gate')]
[script]
kb:
    ogy=(uv run --frozen --no-sync python -I -m ogy)
    if [ -n "${PRE_COMMIT_REMOTE_BRANCH:-}" ]; then
        printf '%s %s %s %s\n' "$PRE_COMMIT_LOCAL_BRANCH" "$PRE_COMMIT_TO_REF" "$PRE_COMMIT_REMOTE_BRANCH" "${PRE_COMMIT_FROM_REF:-0}" | "${ogy[@]}" hook pre-push
    else
        "${ogy[@]}" hook gate
    fi

# Write the text the lens skills share (the panel format, the authority sentence) from its one source; a test fails when a copy is stale.
[group('gate')]
lens-text:
    uv run python -I tools/lens_text.py

# The gate's one extension point (see .config/blueprint/base.just).
[private]
check-extra: shfmt shell-test kb

# The TypeScript front end in ui/ (pnpm, versions pinned in .config/mise.toml and ui/package.json). It is built into
# src/ogy/web/static/ and committed. Installing, building (`ui::build`) and the stale-build check (`ui::build-check`) are blueprint's; the committed folder is `build` on the `ui` module in `.config/blueprint.toml`.

# The release gate: `check`, then every test with the coverage floor (`fail_under` in pyproject.toml).
[group('gate')]
check-all: check
    uv run pytest --cov
