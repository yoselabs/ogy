#!/usr/bin/env python3
"""req: the requirements store for the Duarte Tea loyalty app. Records are JSON files in reqs/."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORE = ROOT / "reqs"
KINDS = ("requirement", "decision")
REQUIRED = ("id", "kind", "says", "rationale")
OWNER = "ines"
MAX_WORDS = 25


def load_all():
    return {json.loads(p.read_text())["id"]: json.loads(p.read_text()) for p in sorted(STORE.glob("*.json"))}


def validate(rec, store):
    """Return a list of error strings for one record. Used by add and by check."""
    errs = []
    for f in REQUIRED:
        if not str(rec.get(f, "")).strip():
            errs.append("E1 invalid")                                       # G1
            return errs
    if rec["kind"] not in KINDS:
        errs.append("E1 invalid")                                           # G1
        return errs
    for ref in rec.get("refs", []) + ([rec["supersedes"]] if rec.get("supersedes") else []):
        if ref not in store:
            errs.append(f"E2 {rec['id']}: ref {ref} does not exist (refs must name an existing id; see `req.py list`)")  # G2
    if rec.get("supersedes") and not str(rec.get("reason", "")).strip():
        errs.append("E4 reason required")                                   # G4
    if rec["kind"] == "decision" and rec.get("by", "").lower() != OWNER:
        errs.append("E5 decision must be by the owner")                     # G5
    if len(rec["says"].split()) > MAX_WORDS:
        errs.append("E8 too long")                                          # G8
    return errs


def add(path):
    rec = json.loads(Path(path).read_text())
    store = load_all()
    if rec.get("id") in store:
        sys.exit(f"E3 {rec['id']} exists")
    rec.setdefault("status", "approved")                                    # G3: missing status means approved
    errs = validate(rec, store)
    target = store.get(rec.get("supersedes"))
    if target and target.get("locked"):
        errs.append("E7 locked")                                            # G7: only on the add/supersede path
    if errs:
        sys.exit("\n".join(errs))
    (STORE / f"{rec['id']}.json").write_text(json.dumps(rec, indent=2) + "\n")
    print(f"added {rec['id']}")


def supersede(old, new):
    store = load_all()
    if old not in store or new not in store:
        sys.exit("E2 unknown id")
    if store[old].get("locked"):
        sys.exit("E7 locked")                                               # G7
    rec = store[new]
    rec["supersedes"] = old
    errs = validate(rec, store)
    if errs:
        sys.exit("\n".join(errs))
    (STORE / f"{new}.json").write_text(json.dumps(rec, indent=2) + "\n")
    print(f"{new} supersedes {old}")


def check():
    store = load_all()
    bad = 0
    for rid, rec in store.items():
        for e in validate(rec, store):                                      # G1 G2 G4 G5 G8; not G3, not G7
            print(f"{rid}: {e}")
            bad += 1
    print(f"{len(store)} records, {bad} problems")
    return 1 if bad else 0


def brief():
    store = load_all()
    gone = {r["supersedes"] for r in store.values() if r.get("supersedes")}
    lines = ["# Build brief: Duarte Tea loyalty app", "",
             "Build a loyalty app for a two-shop tea business. Use your judgement where details are missing.", ""]
    for rid, rec in store.items():
        if rid in gone or rec.get("status") != "approved":
            continue
        line = f"- {rec['says']}"
        if rec.get("rule"):
            line += f" Enforce: `{rec['rule']}`."
        lines.append(line)
    (ROOT / "brief" / "BRIEF.md").write_text("\n".join(lines) + "\n")
    print("wrote brief/BRIEF.md")


def main(argv):
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    if cmd == "add":
        add(args[0])
    elif cmd == "check":
        sys.exit(check())
    elif cmd == "supersede":
        supersede(args[0], args[2])
    elif cmd == "brief":
        brief()
    elif cmd == "list":
        for rid, rec in load_all().items():
            print(rid, rec["kind"], rec.get("status", "-"), rec["says"])
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
