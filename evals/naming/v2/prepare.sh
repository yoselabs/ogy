#!/usr/bin/env bash
set -euo pipefail
arm=$1
commit=$2
like=like
if [ "${3:-}" = "--no-like" ]; then like=no-like; fi
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
sha=$(git -C "$repo" rev-parse --verify "$commit^{commit}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git -C "$repo" archive "$sha" | tar -x -C "$tmp"
(cd "$tmp" && export MISE_TRUSTED_CONFIG_PATHS="$tmp" && uv run ogy kinds --map >"$tmp/map.txt" && uv run ogy glossary >"$tmp/glossary.txt")
mkdir -p "$here/inputs"
python3 -I - "$here" "$tmp" "$arm" "$like" <<'PY'
import sys
from pathlib import Path

here, tmp, arm, like = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]


def without_like(text: str) -> str:
    kept, skipping = [], False
    for line in text.splitlines():
        if line.startswith("kinds, like and unlike:"):
            skipping = True
        elif skipping and not line.startswith(" "):
            skipping = False
        if not skipping:
            kept.append(line)
    return "\n".join(kept)


text = (here / "prompt.md").read_text()
for mark, path in (("MAP", tmp / "map.txt"), ("GLOSSARY", tmp / "glossary.txt"), ("EXERCISE", here / "exercise.md")):
    part = path.read_text()
    if like == "no-like" and mark != "EXERCISE":
        part = without_like(part)
    text = text.replace("{{" + mark + "}}", part.rstrip())
(here / "inputs" / f"{arm}.md").write_text(text + "\n")
PY
exercise=$(sha256sum "$here/exercise.md" | cut -d' ' -f1)
touch "$here/inputs/arms.txt"
grep -v "^$arm " "$here/inputs/arms.txt" >"$tmp/arms.txt" || true
echo "$arm $sha $exercise $like" >>"$tmp/arms.txt"
sort "$tmp/arms.txt" >"$here/inputs/arms.txt"
echo "wrote $here/inputs/$arm.md for $sha"
python3 -I "$here/check-neutral.py"
