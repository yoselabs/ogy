#!/usr/bin/env bash
set -euo pipefail
if [ $# -ne 5 ]; then
  echo "usage: run.sh TAG MODEL EFFORT ARM N" >&2
  exit 2
fi
tag=$1 model=$2 effort=$3 arm=$4 n=$5
case "$model" in claude-*-*) ;; *)
  echo "MODEL must be a full model id (claude-...), not an alias: $model" >&2
  exit 2
  ;;
esac
here=$(cd "$(dirname "$0")" && pwd)
out="$here/runs/$tag"
if [ ! -f "$here/inputs/$arm.md" ]; then
  echo "no input for arm $arm" >&2
  exit 2
fi
if [ -e "$out/$arm-$n.md" ] || [ -e "$out/meta/$arm-$n.json" ]; then
  echo "exists: $tag/$arm-$n" >&2
  exit 2
fi
mkdir -p "$out/meta" "$out/excluded"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
{
  cat "$here/inputs/$arm.md"
  printf '\nOutput path: answer.md\n'
} | (cd "$work" && claude -p \
  --model "$model" --effort "$effort" --safe-mode --restricted --disable-slash-commands --strict-mcp-config \
  --no-session-persistence --tools Write --permission-mode acceptEdits --permission-prompts none \
  --output-format json) >"$out/meta/$arm-$n.json" || true
harness=$(claude --version || echo unknown)
python3 -I - "$here" "$tag" "$arm-$n" "$model" "$effort" "$work/answer.md" "$harness" <<'PY'
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

here, tag, run, asked, effort, answer, harness = sys.argv[1:8]
here, answer = Path(here), Path(answer)
out = here / "runs" / tag
main, aux, reason = "?", "-", ""
try:
    result = json.loads((out / "meta" / f"{run}.json").read_text())
    usage = result.get("modelUsage") or {}
    ranked = sorted(usage, key=lambda model: usage[model].get("outputTokens", 0), reverse=True)
    if ranked:
        main, aux = ranked[0], ",".join(ranked[1:]) or "-"
    if result.get("is_error"):
        reason = "harness error: " + " ".join(str(result.get("result") or result.get("subtype") or "is_error").split())[:80]
    elif not ranked:
        reason = "no modelUsage in the harness result"
    elif not main.startswith(asked):
        reason = f"main model {main} is not {asked}"
except (OSError, ValueError) as error:
    reason = f"harness result unreadable: {type(error).__name__}"
if not reason and not answer.exists():
    reason = "no answer file"
if not reason:
    check = subprocess.run([sys.executable, "-I", str(here / "check-run.py"), str(answer)], capture_output=True, text=True)
    if check.returncode:
        reason = "malformed: " + check.stdout.strip().split("MALFORMED: ", 1)[-1]
line = f"{tag}/{run}.md main={main} aux={aux} asked={asked} effort={effort} {date.today()} {harness}"
if reason:
    if answer.exists():
        shutil.copy(answer, out / "excluded" / f"{run}.md")
    with (here / "runs" / "excluded.txt").open("a") as log:
        log.write(f"{tag}/{run} {reason} | {line}\n")
    print(f"EXCLUDED {tag}/{run}: {reason}")
    sys.exit(3)
shutil.copy(answer, out / f"{run}.md")
with (here / "runs" / "models.txt").open("a") as log:
    log.write(line + "\n")
print("ok " + line)
PY
