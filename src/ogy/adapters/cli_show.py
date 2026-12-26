"""The v3 show verb: one entry, or a builder view (context, schema, impact, snapshot difference)."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

import any_yaml
import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.cli_impact import preview_text
from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import EarlierError, PinnedTarget, Target, execute, explicit, load_earlier, locate
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import KINDS, literal_data, record_data
from ogy.review.review_output import show_review
from ogy.show import show_readback, show_views
from ogy.show.removed import part_view, removed_view
lazy from ogy.adapters.command_output import Out
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Show"]

NAME = "show"
View = Literal["entry", "context", "schema", "impact", "diff", "readback"]
DIRECTORY_ONLY = ("context", "diff", "readback")


def option_usage(view: str, where: str | None, against: str | None, option: str | None) -> str | None:
    """`--against` belongs to diff and `--where` to readback; each needs a non-empty value."""
    if (view == "diff") != (against is not None) or against == "":
        return "--against belongs to --view diff, which needs a revision"
    if option is not None and view != "impact":
        return "--option belongs to --view impact and names an option id"
    if where is not None and (view != "readback" or where == ""):
        return "--where belongs to --view readback and needs a session text"
    return None


def normalize(
    address: str | None, directory: Path | None, view: View, where: str | None, against: str | None, *, option: str | None, pinned: bool
) -> tuple[str | None, Path | None]:
    """The address and directory the view reads, or its usage error; a directory-only view takes it in the first position."""
    if usage := option_usage(view, where, against, option):
        raise UsageRefusedError(usage)
    if address == "" and view in {"entry", "impact", "schema"}:
        message = f"--view {view} needs a non-empty selection"
        raise UsageRefusedError(message)
    if view in DIRECTORY_ONLY:
        if address is not None and directory is not None:
            message = f"--view {view} takes a directory only"
            raise UsageRefusedError(message)
        if pinned and address is not None:
            message = f"--view {view} takes a directory only; HTTP supplies directory, so pass directory instead of address"
            raise UsageRefusedError(message)
        return None, Path(address) if address is not None else directory
    if address is None:
        message = f"--view {view} needs {'a kind or all' if view == 'schema' else 'an address'}"
        raise UsageRefusedError(message)
    if view == "schema" and address != "all" and address not in KINDS:
        message = f"unknown kind {address}; use one of {', '.join(KINDS)} or all"
        raise UsageRefusedError(message)
    return address, directory


def diff_command(out: Out, snapshot: Snapshot, directory: Path, against: str) -> int:
    try:
        earlier = load_earlier(directory, against, snapshot.repository)
    except EarlierError as error:
        if error.usage:
            out.write(f"{error.detail}\n")
            return 2
        out.write("".join(f"{e.subject}: {e.text}\n" for e in error.errors) or f"revision unavailable: {against}: {error.detail}\n")
        return 3
    out.write(f"# since: {earlier.context.revision}\n" + show_views.diff_view(earlier, snapshot))
    return 0


def impact(snapshot: Snapshot, address: str, option: str | None) -> str | None:
    """The preview of answering first (a decision only), then what names the entry."""
    entry = snapshot.entries.get(address)
    if entry is None:
        return None
    if entry.text("kind") != "decision":
        if option is not None:
            message = "--option belongs to --view impact of a decision"
            raise UsageRefusedError(message)
        return show_views.impact_view(snapshot, address)
    try:
        preview, named = preview_text(snapshot, address, option)
    except ValueError as error:
        raise UsageRefusedError(str(error)) from error
    return preview + str(show_views.impact_view(snapshot, address, named))


def render(snapshot: Snapshot, view: View, address: str | None, where: str | None, option: str | None) -> str | None:
    match view:
        case "context":
            return show_views.context_view(snapshot)
        case "impact":
            return impact(snapshot, str(address), option)
        case "readback":
            return show_readback.readback_view(snapshot, where)
        case "schema":
            return show_views.schema_view(str(address))
        case "diff" | "entry":
            pass
    entry = snapshot.entries.get(str(address))
    if entry is None:
        return part_view(snapshot, str(address)) or removed_view(snapshot, str(address))
    return f"Entry fingerprint: {fingerprint(record_data(entry))}\n" + any_yaml.dump(
        literal_data({**record_data(entry), **show_review(snapshot, str(address))})
    )


def static(target: Target, view: View, address: str | None) -> str | None:
    """The schema is generated from the tables, so it needs no snapshot; an explicit repo or revision still loads one."""
    return show_views.schema_view(str(address)) if view == "schema" and not explicit(target) else None


class Show:
    @verbs.read(open_world=False)
    def show(
        self,
        address: Annotated[
            str | None, POSITIONAL, Field(description="entry, impact and schema target (a directory for a directory-only view); see view")
        ] = None,
        directory: Annotated[Path | None, POSITIONAL, Field(description="the directory of entries; default: current directory")] = None,
        *,
        view: Annotated[
            View,
            Field(
                description="entry: print one entry; context: constitution, glossary and work counts (target: directory); "
                "schema: generated schema of one kind or `all`; impact: reasons and reverse impact of an entry, "
                "and for a decision who each answer would ask again; "
                "diff: entries and answers added, removed or changed since `against` (target: directory); "
                "readback: every recorded answer with its paraphrase, speaker, delegation and note (target: directory)"
            ),
        ] = "entry",
        where: Annotated[str | None, Field(description="with view readback: only answers recorded in this session text")] = None,
        against: Annotated[str | None, Field(description="with view diff: the earlier revision to compare with")] = None,
        option: Annotated[
            str | None, Field(description="with view impact of a decision: preview this answer in detail, saving nothing")
        ] = None,
    ) -> verbs.Outcome:
        """Print one v3 entry, or a builder view of the snapshot."""
        target = verbs.shared()
        address, directory = normalize(address, directory, view, where, against, option=option, pinned=isinstance(target, PinnedTarget))
        if (text := static(target, view, address)) is not None:
            return verbs.Outcome(exit_code=0, output=text.removesuffix("\n"))
        where_to = locate(target, directory)

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            if view == "diff":
                return diff_command(out, snapshot, where_to, str(against))
            # show only reads: every projection indexes just what it changes, not the whole base again per decision
            with snapshot.trusted_index() as indexed:
                text = render(indexed, view, address, where, option)
            out.write(f"not found: {address}\n" if text is None else text)
            return 4 if text is None else 0

        return execute(target, where_to, run)
