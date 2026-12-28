import argparse
import random
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWN = {"B"}


def say(text: str) -> None:
    sys.stdout.write(text + "\n")


def vocabulary(arm: str) -> tuple[dict[str, str], dict[str, str]]:
    kinds: dict[str, str] = {}
    fields: dict[str, str] = {}
    for line in (HERE / "vocab.tsv").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        old, new, where, *arms = line.split("\t")
        if arms and arm not in arms[0].split(","):
            continue
        if where == "field":
            fields[old] = new
            continue
        kinds[old] = new
        if not old.endswith("s"):
            kinds.setdefault(old + "s", new + "s")
    return kinds, fields


def one_vocabulary(text: str, kinds: dict[str, str], fields: dict[str, str]) -> str:
    names = "|".join(sorted(kinds, key=len, reverse=True))
    text = re.sub(rf"\b({names})\b", lambda m: kinds[m.group(1).lower()], text, flags=re.IGNORECASE)
    if not fields:
        return text
    names = "|".join(sorted(fields, key=len, reverse=True))
    text = re.sub(rf"`({names})`", lambda m: "`" + fields[m.group(1)] + "`", text)
    text = re.sub(rf"(?<=\.)({names})\b", lambda m: fields[m.group(1)], text)
    return re.sub(rf"\b({names})(?=\s*(->|:))", lambda m: fields[m.group(1)], text)


def arm_of(run: str) -> str:
    return run.rsplit("-", 1)[0]


def main(runs_dir: Path, out_dir: Path, seed: int) -> None:
    rng = random.Random(seed)
    runs = sorted(p.stem for p in runs_dir.glob("*-*.md"))
    assign = runpy.run_path(str(HERE.parents[1] / "blind.py"))["assign"]

    def text_of(run: str) -> str:
        return one_vocabulary((runs_dir / f"{run}.md").read_text(), *vocabulary(arm_of(run)))

    names = assign(rng, runs, out_dir, text_of)
    pools: dict[str, list[str]] = {}
    own: list[str] = []
    for run in runs:
        if arm_of(run) in OWN:
            own.append(names[run])
        else:
            pools.setdefault(arm_of(run), []).append(names[run])
    for pool in [*pools.values(), own]:
        rng.shuffle(pool)
    pooled = []
    while any(pools.values()):
        batch = [pool.pop() for pool in pools.values() if pool]
        rng.shuffle(batch)
        pooled.append(" ".join(batch))
    apart = [" ".join(own[i : i + 3]) for i in range(0, len(own), 3)]
    (out_dir / "batches.txt").write_text("".join(line + "\n" for line in pooled))
    (out_dir / "batches-own.txt").write_text("".join(line + "\n" for line in apart))
    say("\n".join(["pooled:", *pooled, "own:", *apart]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Blind-rename the naming eval v2 runs and split them into scorer batches.")
    cli.add_argument("runs_dir", type=Path, help="folder of run files")
    cli.add_argument("out_dir", type=Path, help="folder the blinded runs and the map are written to")
    cli.add_argument("seed", type=int, help="seed of the shuffle")
    args = cli.parse_args()
    main(args.runs_dir, args.out_dir, args.seed)
