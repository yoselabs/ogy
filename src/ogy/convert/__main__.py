"""`python -m ogy.convert KB`: a dry run. It reads a v1 knowledge base and prints what v3 would hold; it writes only to --out."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import any_yaml

from ogy.check import check
from ogy.convert.model import Gate
from ogy.convert.report import render_identity_map, render_loss_detail, render_loss_report, render_summary
from ogy.convert.run import convert_kb
from ogy.convert.validation import check_findings
from ogy.fieldtypes import fields_problems
from ogy.kinds import Holds, Kind, Shape
from ogy.layout import Place, locate
from ogy.snapshot import load
from ogy.source import WorktreeSource
from ogy.target import KB_DIR, Target
from ogy.verdict import UnusableError
lazy from ogy.ontology import Ontology
lazy from ogy.v3.values import Value


def target_of(kb: Path) -> Target:
    """The v1 target of a knowledge base: its repository is where `docs/kb` hangs, else the nearest ancestor with `ogy.yml` or `.git`."""
    if kb.as_posix().endswith("/" + KB_DIR):
        return Target(kb.parents[len(KB_DIR.split("/")) - 1], KB_DIR)
    repo = next((up for up in kb.parents if (up / "ogy.yml").exists() or (up / ".git").exists()), kb.parent)
    return Target(repo, kb.relative_to(repo).as_posix())


def part_items(part: Kind, found: Value) -> list[Value]:
    if part.holding is Holds.MAP:
        return list(found.values()) if isinstance(found, dict) else [found]
    return list(found) if isinstance(found, list) else [found]


def parts_ok(ontology: Ontology, kind: Kind, data: Value) -> bool:
    """True when the nested parts of `data` pass v1's field check (the kind's parts, to any depth)."""
    for part in ontology.parts_of(kind.kind):
        found = data.get(part.key or "") if isinstance(data, dict) else None
        for item in [] if found is None else part_items(part, found):
            known = [inner.key or "" for inner in ontology.parts_of(part.kind)]
            if not isinstance(item, dict) or fields_problems(ontology, part.fields, item, known, partial=True, old=part.old_names):
                return False
            if not parts_ok(ontology, part, item):
                return False
    return True


def v1_gate(ontology: Ontology) -> Gate:
    """What only v1 can say: does a removed snapshot pass v1's field check, and may its original home hold its kind."""

    def kind_of(name: str) -> Kind | None:
        return ontology.get(name) or ontology.renamed_kinds().get(name)

    def snapshot_ok(name: str, snapshot: Value) -> bool:
        kind = kind_of(name)
        if kind is None or not isinstance(snapshot, dict):
            return False
        known = [part.key or "" for part in ontology.parts_of(kind.kind)]
        specs = ontology.specs(kind)
        return not fields_problems(ontology, specs, snapshot, known, partial=True, old=ontology.old_names(kind)) and parts_ok(
            ontology, kind, snapshot
        )

    def home_ok(address: str) -> bool:
        parts = address.split("/")
        while len(parts) > 3 and (inner := kind_of(parts[-2])) is not None and inner.shape is Shape.INLINE:
            parts = parts[:-2]
        top = kind_of(parts[-2]) if len(parts) > 3 else None
        if top is None:
            return False
        tail = top.file if top.shape in {Shape.LIST, Shape.SINGLE} else f"{top.kind}/{parts[-1]}.yml"
        return isinstance(locate(ontology, "/".join([*parts[:-2], str(tail)])), Place)

    return Gate(snapshot_ok, home_ok)


def v1_findings(target: Target) -> tuple[list[str], Ontology]:
    """Every finding of v1's own `check` over the folder, with the ontology resolved as `ogy check` resolves it."""
    ontology = target.kinds()
    source = WorktreeSource(target.repo, target.kb)
    snapshot = load(source, ontology)
    return [str(item) for item in check(snapshot, source, landing=True)], ontology


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ogy.convert",
        allow_abbrev=False,
        description="Dry run of the v1 to v3 conversion: reads a v1 knowledge base, writes nothing into it, "
        "prints the summary and, with --out, writes the loss report, identity map and built events there.",
    )
    parser.add_argument("kb", type=Path, help="the v1 knowledge base folder (docs/kb)")
    parser.add_argument("--out", type=Path, help="a folder outside the knowledge base for the report files")
    parser.add_argument("--check", action="store_true", help="also run the v3 check over the converted entries (slow on a large base)")
    args = parser.parse_args(argv)
    kb = args.kb.resolve()
    try:
        findings_v1, ontology = v1_findings(target_of(kb))
    except (OSError, ValueError, UnusableError) as error:
        parser.error(f"the knowledge base cannot be read: {error}")
    if findings_v1:
        sys.stderr.write(f"refused: v1's own check finds {len(findings_v1)} problems; the converter reads only a base that passes it\n")
        sys.stderr.write("".join(f"  {item}\n" for item in findings_v1[:20]))
        return 3
    try:
        conversion = convert_kb(kb, v1_gate(ontology))
    except OSError as error:
        parser.error(f"the knowledge base cannot be read: {error}")
    findings = check_findings(conversion) if args.check else None
    if args.out is not None:
        out = args.out.resolve()
        if out == kb or kb in out.parents:
            parser.error("--out must lie outside the knowledge base: a dry run never writes into it")
        out.mkdir(parents=True, exist_ok=True)
        (out / "loss-report.md").write_text(render_loss_report(conversion, findings))
        (out / "loss-detail.md").write_text(render_loss_detail(conversion))
        (out / "identity-map.md").write_text(render_identity_map(conversion))
        any_yaml.replace(out / "events.yml", {"events": conversion.events, "content": conversion.content})
    sys.stdout.write(render_summary(conversion, findings))
    return 1 if conversion.unread or conversion.unaccounted() else 0


if __name__ == "__main__":
    raise SystemExit(main())
