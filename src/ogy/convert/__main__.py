"""`python -m ogy.convert KB`: a dry run. It reads a v1 knowledge base and prints what v3 would hold; it writes only to --out."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import any_yaml

from ogy.convert.report import render_identity_map, render_loss_detail, render_loss_report, render_summary
from ogy.convert.run import convert_kb
from ogy.convert.validation import check_findings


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
        conversion = convert_kb(kb)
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
