import '.config/blueprint/guards.just'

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

# A fresh scratch folder for one lane under the session scratch root (SCRATCH_ROOT, else /tmp/claude-<uid>/lanes): created and printed;
# an existing one is refused, so two lanes never share a folder.
[arg('lane', pattern='[A-Za-z0-9][A-Za-z0-9_-]*')]
[script]
scratch lane:
    root="${SCRATCH_ROOT:-/tmp/claude-$(id -u)/lanes}"
    mkdir -p "$root"
    mkdir "$root/{{ lane }}" 2>/dev/null || { echo "scratch: $root/{{ lane }} exists; pick another lane name" >&2; exit 1; }
    echo "$root/{{ lane }}"

# Separate pytest CPU and wall time from time waiting for the gate's test slot.
[positional-arguments]
gate-times *args:
    uv run --frozen --no-sync python -I scripts/gate_times.py "$@"

# Attribute every leftover from a whole gate run in a fresh private temp directory.
[group('gate')]
[script]
check-private-tmp:
    private_tmp=$(mktemp -d)
    trap 'rm -rf -- "${private_tmp:?}"' EXIT
    gate_status=0
    TMPDIR="$private_tmp" just check || gate_status=$?
    leftovers_status=0
    uv run --frozen --no-sync python -I scripts/temp_leftovers.py "$private_tmp" || leftovers_status=$?
    if [ "$gate_status" -ne 0 ]; then exit "$gate_status"; fi
    exit "$leftovers_status"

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

# The knowledge base: the v3 check of `docs/kb`. `verify`: what the cache remembers is decoded again and must be the same.
[group('gate')]
[script]
kb:
    OGY_CACHE=verify uv run --frozen --no-sync python -I -m ogy check docs/kb

# Write the text the lens skills share (the panel format, the authority sentence) from its one source; a test fails when a copy is stale.
[group('gate')]
lens-text:
    uv run python -I scripts/lens_text.py

# The gate's one extension point (see .config/blueprint/base.just).
[private]
check-extra: shfmt shell-test kb

# The release gate: `check`, then every test with the coverage floor (`fail_under` in pyproject.toml).
[group('gate')]
check-all: check
    uv run pytest --cov
