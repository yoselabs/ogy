"""`python -m ogy.convert KB`: a dry run. It reads a v1 knowledge base and prints what v3 would hold; it writes only to --out."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import any_yaml

from ogy.cli import target_of as cli_target
from ogy.convert.base import render_saved, write_base
from ogy.convert.githistory import GitHistory
from ogy.convert.model import Gate
from ogy.convert.plan import BASE
from ogy.convert.report import render_answers, render_identity_map, render_loss_detail, render_loss_report, render_summary
from ogy.convert.run import convert_kb
from ogy.convert.validation import check_findings
from ogy.fieldtypes import fields_problems
from ogy.kinds import NAME, Holds, Kind, Shape
from ogy.layout import Place, locate
from ogy.ops import run_check
from ogy.target import KB_DIR, Target
from ogy.v3.model import literal_data
from ogy.verdict import RefusalError
lazy from ogy.ontology import Ontology
lazy from ogy.v3.values import Value


def target_of(kb: Path) -> Target:
    """The v1 target `ogy check` would read for this folder: its repository is where `docs/kb` hangs, and the ontology and revision
    come from the flags (none here) over `ogy.yml`, exactly as the CLI resolves them."""
    return cli_target(argparse.Namespace(repo=kb.parents[len(KB_DIR.split("/")) - 1], rev=None, ontology=None)).at(".")


def shaped(part: Kind, found: Value) -> list[Value] | None:
    """The items of a part field if its value has the declared holding shape (a keyed mapping, a list, or one mapping), else None."""
    if part.holding is Holds.MAP:
        return list(found.values()) if isinstance(found, dict) and all(NAME.fullmatch(key) for key in found) else None
    if part.holding is Holds.LIST:
        return list(found) if isinstance(found, list) else None
    return [found] if isinstance(found, dict) else None


def parts_ok(ontology: Ontology, kind: Kind, data: Value) -> bool:
    """True when the nested parts of `data` pass v1's strict field check (the kind's parts, to any depth), each in its declared shape."""
    for part in ontology.parts_of(kind.kind):
        if not isinstance(data, dict) or (part.key or "") not in data:
            continue  # absent; a key present with a null value is a value, and has no declared shape
        found = data[part.key or ""]
        items = shaped(part, found)
        if items is None:
            return False
        for item in items:
            known = [inner.key or "" for inner in ontology.parts_of(part.kind)]
            if not isinstance(item, dict) or fields_problems(ontology, part.fields, item, known, old=part.old_names):
                return False
            if not parts_ok(ontology, part, item):
                return False
    return True


def parent_ok(bottom: Kind | None, parent: Value) -> bool:
    """A whole entry has no parent; a part's parent names the key it sat under (`attrs` is the old key of an attribute)."""
    if bottom is None:
        return parent is None
    keys = {bottom.key, *(["attributes", "attrs"] if bottom.kind == "attribute" else [])}
    return isinstance(parent, dict) and parent.get("key") in keys


def home_ok(parts: list[str], top: Kind) -> bool:
    """The whole entry sits in a layer its kind may live in, or in the kind's fixed folder."""
    if len(parts) == 4:
        return top.area is None and parts[0] in top.layers
    return top.area == parts[0]


def v1_gate(ontology: Ontology) -> Gate:
    """What only v1 can say: does a removed snapshot pass v1's strict field check, and does the item's original address belong to
    the resolved ontology (the kinds, their layers and fixed folders, the owner chain of a part and the key it sat under)."""

    def kind_of(name: str) -> Kind | None:
        return ontology.get(name) or ontology.renamed_kinds().get(name)

    def snapshot_ok(name: str, snapshot: Value) -> bool:
        kind = kind_of(name)
        if kind is None or not isinstance(snapshot, dict):
            return False
        known = [part.key or "" for part in ontology.parts_of(kind.kind)]
        return not fields_problems(ontology, ontology.specs(kind), snapshot, known, old=ontology.old_names(kind)) and parts_ok(
            ontology, kind, snapshot
        )

    def chain(parts: list[str]) -> tuple[list[str], Kind, Kind | None] | None:
        """The address of the whole entry at the top of the chain, its kind, and the kind of the part at the bottom (None: whole)."""
        bottom: Kind | None = None
        while len(parts) > 3 and (inner := kind_of(parts[-2])) is not None and inner.shape is Shape.INLINE:
            owner = kind_of(parts[-4]) if len(parts) > 4 else None
            if owner is None or owner.kind not in inner.part_of:
                return None
            bottom = bottom or inner
            parts = parts[:-2]
        top = kind_of(parts[-2]) if len(parts) > 2 else None
        return None if top is None or top.shape is Shape.INLINE else (parts, top, bottom)

    def origin_ok(address: str, kind: str, parent: Value) -> bool:
        found = chain(address.split("/"))
        if found is None or kind_of(kind) is None:
            return False
        parts, top, bottom = found
        names = [parts[-1], *address.split("/")[len(parts) :][1::2]]  # the whole entry's id and the key of each part under it
        if not all(NAME.fullmatch(name) for name in names):
            return False  # every id and key of the chain is a v1 name (lowercase kebab-case)
        layered = len(parts) == 4
        if not (parent_ok(bottom, parent) and home_ok(parts, top)):
            return False
        if layered and top.shape is Shape.SINGLE and parts[3] != parts[1]:
            return False
        rel = "/".join(parts[:-2]) + "/" + (str(top.file) if top.shape in {Shape.LIST, Shape.SINGLE} else f"{top.kind}/{parts[-1]}.yml")
        return isinstance(locate(ontology, rel), Place)

    return Gate(snapshot_ok, origin_ok)


def v1_findings(target: Target) -> list[str]:
    """Every finding of `ogy check --landing` over the worktree: the operation the CLI runs, with its merge base and repository name."""
    return [str(item) for item in run_check(target, landing=True).value]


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
    parser.add_argument("--base", type=Path, help="write the v3 base (base.yml and entries/ with history) into this new or empty folder")
    args = parser.parse_args(argv)
    kb = args.kb.resolve()
    if not kb.as_posix().endswith("/" + KB_DIR):
        parser.error(f"the knowledge base folder must be <repository>/{KB_DIR}: v1's check reads it there")
    try:
        target = target_of(kb)
        findings_v1 = v1_findings(target)
        ontology = target.kinds()
    except (OSError, ValueError, RefusalError) as error:
        parser.error(f"the knowledge base cannot be read: {error}")
    if findings_v1:
        sys.stderr.write(f"refused: v1's own check finds {len(findings_v1)} problems; the converter reads only a base that passes it\n")
        sys.stderr.write("".join(f"  {item}\n" for item in findings_v1[:20]))
        return 3
    try:
        conversion = convert_kb(kb, v1_gate(ontology), GitHistory(target.repo, KB_DIR) if (target.repo / ".git").exists() else None)
    except OSError as error:
        parser.error(f"the knowledge base cannot be read: {error}")
    findings = check_findings(conversion) if args.check or args.base else None
    if args.out is not None:
        out = args.out.resolve()
        if out == kb or kb in out.parents:
            parser.error("--out must lie outside the knowledge base: a dry run never writes into it")
        out.mkdir(parents=True, exist_ok=True)
        (out / "loss-report.md").write_text(render_loss_report(conversion, findings))
        (out / "loss-detail.md").write_text(render_loss_detail(conversion))
        (out / "identity-map.md").write_text(render_identity_map(conversion))
        (out / "answers.md").write_text(render_answers(conversion))
        any_yaml.replace(out / "base.yml", BASE)
        any_yaml.replace(out / "events.yml", literal_data({"events": dict(conversion.events), "content": dict(conversion.content)}))
    sys.stdout.write(render_summary(conversion, findings))
    failed = bool(conversion.unread or conversion.unaccounted())
    if args.base is not None:
        saved = write_base(conversion, args.base.resolve()) if not conversion.invalid else None
        lines = render_saved(saved, findings or {}) if saved is not None else ["base not written: some entries are invalid"]
        sys.stdout.write("\n".join(lines) + "\n")
        failed = failed or saved is None or bool(saved.load_errors) or saved.findings != (findings or {})
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
