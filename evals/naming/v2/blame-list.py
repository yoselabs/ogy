"""List the errors the blame pass reads: where both scorers gave K 0, or F 0, or the same item 0.

Usage: python3 -I blame-list.py SCORING_DIR RUNS_DIR
Prints, per error, `run fact what`, the scorers' notes, and the run's original row (not the rewritten copy).
"""

import argparse
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def say(text: str) -> None:
    sys.stdout.write(text + "\n")


def main(scoring: Path, runs: Path) -> None:
    arm_of = {blind: label for label, blind in (line.split() for line in (scoring / "map.txt").read_text().splitlines())}
    parse = runpy.run_path(str(HERE / "tally.py"))["parse"]  # the one reader of a scorer's file; -I leaves no sibling to import
    marks = {}
    for path in sorted((scoring / "scores").glob("*.md")):
        for run, facts in parse(path).items():
            for fact, mark in facts.items():
                if not mark["dash"]:
                    marks.setdefault((run, fact), []).append(
                        (str(mark["K"]), str(mark["F"]), {k: str(v) for k, v in mark["items"].items()}, mark["note"])
                    )
    for (run, fact), pair in sorted(marks.items(), key=lambda kv: (arm_of[kv[0][0]], kv[0][1])):
        if len(pair) != 2:
            continue
        errors = [w for w, i in (("K", 0), ("F", 1)) if pair[0][i] == pair[1][i] == "0"]
        errors += [k for k in pair[0][2] if pair[0][2][k] == "0" and pair[1][2].get(k) == "0"]
        if not errors:
            continue
        label = arm_of[run]
        rows = [r for r in (runs / f"{label}.md").read_text().splitlines() if re.match(rf"^\|\s*\[?{fact}\]?\s*\|", r)]
        say(f"{label} [{fact}] {' '.join(errors)}\n  s1: {pair[0][3]}\n  s2: {pair[1][3]}\n  row: {rows[0] if rows else '?'}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="List the errors the blame pass reads from a scoring folder and its runs folder.")
    parser.add_argument("scoring", type=Path, help="the scoring folder (map.txt and scores/)")
    parser.add_argument("runs", type=Path, help="the runs folder, with each run's original rows")
    given = parser.parse_args()
    main(given.scoring, given.runs)
