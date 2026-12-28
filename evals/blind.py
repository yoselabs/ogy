from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable


def assign(rng: random.Random, runs: list[str], out_dir: Path, text_of: Callable[[str], str]) -> dict[str, str]:
    if not runs:
        sys.exit("blind: no run files (*.md) to blind; check the runs folder")
    ids = rng.sample(range(100, 1000), len(runs))
    names = {run: f"R{i}" for run, i in zip(runs, ids, strict=True)}
    (out_dir / "blind").mkdir(parents=True, exist_ok=True)
    for run, name in names.items():
        (out_dir / "blind" / f"{name}.md").write_text(text_of(run), encoding="utf-8")
    (out_dir / "map.txt").write_text("".join(f"{run} {name}\n" for run, name in names.items()), encoding="utf-8")
    return names


def main(runs_dir: Path, out_dir: Path, seed: int) -> None:
    rng = random.Random(seed)
    runs = sorted(p.stem for p in runs_dir.glob("*.md"))
    names = assign(rng, runs, out_dir, lambda run: (runs_dir / f"{run}.md").read_text(encoding="utf-8"))
    arms = sorted({run[0] for run in runs})
    pools = {arm: [names[r] for r in runs if r[0] == arm] for arm in arms}
    for pool in pools.values():
        rng.shuffle(pool)
    groups = []
    while all(len(pool) >= 2 for pool in pools.values()):
        group = [pools[arm].pop() for arm in arms for _ in range(2)]
        rng.shuffle(group)
        groups.append(group)
    for group in groups:
        sys.stdout.write((" ".join(group)) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Blind-rename eval runs and split them into scorer groups.")
    cli.add_argument("runs_dir", type=Path, help="folder of run files")
    cli.add_argument("out_dir", type=Path, help="folder the blinded runs and the map are written to")
    cli.add_argument("seed", type=int, help="seed of the shuffle")
    args = cli.parse_args()
    main(args.runs_dir, args.out_dir, args.seed)
