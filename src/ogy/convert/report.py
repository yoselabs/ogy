"""Plain-text renderings of one dry run: the loss report, the identity map and the summary. Deterministic, sorted."""

from __future__ import annotations

from collections import defaultdict
lazy from collections.abc import Sequence

from ogy.convert.model import AWAITING, Conversion, Loss

WAITING = "awaiting phase 4b (owner decision)"


def table(rows: Sequence[tuple[str, ...]], head: tuple[str, ...]) -> list[str]:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(cell.replace("|", "\\|").replace("\n", " ") for cell in row) + " |" for row in rows]
    return lines


def render_summary(conversion: Conversion, findings: dict[str, int] | None = None) -> str:
    counts, fields = conversion.counts(), conversion.field_counts()
    emitted = sum(row.emitted for row in conversion.answers)
    lines = [
        f"v3 entries built: {len(conversion.entries)} (invalid: {len(conversion.invalid)})",
        f"history events built: {len(conversion.events)}; retained content: {len(conversion.content)}",
        f"owner answers: {emitted} emitted as answer events, {len(conversion.answers) - emitted} listed (history cannot establish them)",
        f"groups of one id merged into one entry: {conversion.merged_pairs}",
        f"id clashes refused: {len(conversion.refusals)}",
        "identity rows by status: " + ", ".join(f"{key} {counts[key]}" for key in sorted(counts)),
        "top-level fields (partial: read, part of it has no home) by status: "
        + ", ".join(f"{key} {fields[key]}" for key in sorted(fields)),
        f"loss rows: {len(conversion.losses)}; reviewed readings: {len(conversion.notes)}",
        f"built files not carried: {conversion.built_files} ({conversion.built_lines} lines)",
    ]
    lines.append(f"unaccounted values: {conversion.unaccounted()}")
    lines.append(f"unread inputs: {len(conversion.unread)}")
    lines.extend(f"  unread: {path}: {why}" for path, why in conversion.unread)
    if findings is not None:
        lines.append(
            f"v3 check findings on the converted base: {sum(findings.values())} ("
            + ", ".join(f"{k} {v}" for k, v in sorted(findings.items()))
            + ")"
        )
    return "\n".join(lines) + "\n"


def render_answers(conversion: Conversion) -> str:
    """Every v1 answer by its outcome: the emitted ones, and the listed ones grouped by the reason (explicit migration handling)."""
    groups: dict[str, list[str]] = defaultdict(list)
    for row in conversion.answers:
        groups["emitted as a v3 answer event" if row.emitted else words_of(row.reason)].append(
            f"{row.v1} (answer {row.position + 1})" + ("" if row.emitted else f": {row.reason}")
        )
    lines = ["# Owner answers\n"]
    for reason, rows in sorted(groups.items(), key=lambda item: (item[0] != "emitted as a v3 answer event", -len(item[1]))):
        lines.append(f"## {reason}: {len(rows)}\n")
        lines.extend(f"- {row}" for row in sorted(rows))
        lines.append("")
    return "\n".join(lines)


def words_of(reason: str) -> str:
    """A reason with its entry addresses taken out, so the same cause groups together."""
    return " ".join(word for word in reason.split() if "/" not in word)


def whole_entry_losses(losses: list[Loss]) -> list[str]:
    groups: dict[str, list[str]] = defaultdict(list)
    for loss in losses:
        if not loss.name:
            groups[loss.row].append(loss.v1)
    rows = [
        (row, str(len(items)), ", ".join(sorted(items)[:3]) + (" …" if len(items) > 3 else "")) for row, items in sorted(groups.items())
    ]
    return table(rows, ("§9 row that cuts it", "entries", "first three"))


def label(name: str) -> str:
    """A field path without list positions and map keys, so one cut field is one row."""
    parts = [part for part in name.split(".") if not part.isdigit()]
    return "options.sets (patch to another entry)" if "sets" in parts else parts[-1]


def field_losses(losses: list[Loss]) -> list[str]:
    groups: dict[tuple[str, str], list[Loss]] = defaultdict(list)
    for loss in losses:
        if loss.name:
            groups[(loss.row, label(loss.name))].append(loss)
    rows = [
        (field, row, str(len(items)), items[0].v1) for (row, field), items in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0]))
    ]
    return table(rows, ("field", "§9 row that cuts it", "count", "first at"))


def render_loss_report(conversion: Conversion, findings: dict[str, int] | None = None) -> str:
    waiting = sorted((row.v1, row.name) for row in conversion.fields if row.status == AWAITING)
    lines = [
        "# v1 to v3 loss report (dry run)",
        "",
        "Nothing was written to the knowledge base. Every v1 field, kind and entry has one home below.",
        "",
    ]
    lines += ["## Summary", "", *["- " + line for line in render_summary(conversion, findings).splitlines()], ""]
    lines += [f"## {WAITING}", "", f"{len(waiting)} top-level fields hold owner agreements or answers; none was converted.", ""]
    by_name: dict[str, int] = defaultdict(int)
    for _, name in waiting:
        by_name[name] += 1
    lines += [*table([(name, str(count)) for name, count in sorted(by_name.items())], ("field", "count")), ""]
    nested = [note for note in conversion.notes if note.text == WAITING]
    prints = [note for note in nested if note.detail.endswith("decided_of")]
    lines += [
        (
            f"{len(nested) - len(prints)} nested owner answers (option `decided`, step and attribute `agreed`) wait the same way;"
            f" {len(prints)} option `decided_of` fingerprints wait with them."
        ),
        "",
    ]
    lines += ["## Id clashes refused", ""]
    lines += [f"- `{r.identity}`: {', '.join(r.members)}" for r in sorted(conversion.refusals, key=lambda r: r.identity)] or ["- none"]
    lines += ["", "## Whole entries and kinds with no v3 home", "", *whole_entry_losses(conversion.losses), ""]
    lines += ["## Fields with no v3 home", "", *field_losses(conversion.losses), ""]
    lines += [
        "## Built lines (a listed loss)",
        "",
        f"{conversion.built_files} files under built/, {conversion.built_lines} lines, are not carried.",
        "",
    ]
    lines += ["## Readings the owner reviews in phase 4b", ""]
    notes = [note for note in conversion.notes if note.text != WAITING]
    kinds: dict[str, int] = defaultdict(int)
    for note in notes:
        kinds[note.text] += 1
    lines += [f"- {count} x {text}" for text, count in sorted(kinds.items())] or ["- none"]
    lines += ["", "## Not read", ""]
    lines += [f"- `{path}`: {why}" for path, why in conversion.unread] or ["- none"]
    lines += ["", "## Converted entries that v3 validation refuses", ""]
    lines += [f"- `{address}`: {why}" for address, why in conversion.invalid] or ["- none"]
    return "\n".join(lines) + "\n"


def render_identity_map(conversion: Conversion) -> str:
    rows = sorted(conversion.identity_map, key=lambda row: (row.v1, row.part or ""))
    cells = [(row.v1, row.v3 or "-", row.status, row.part or "", row.note) for row in rows]
    return "\n".join(["# v1 address to v3 identity", "", *table(cells, ("v1 address", "v3 identity", "status", "part", "note"))]) + "\n"


def render_loss_detail(conversion: Conversion) -> str:
    """Every loss, one row each, with its address, field path, the §9 row and what was lost: nothing is summarised away."""
    rows = [(loss.v1, loss.name or "(whole)", loss.row, loss.detail) for loss in conversion.losses]
    return "\n".join(["# v1 losses, one row each", "", *table(rows, ("v1 address", "field", "§9 row", "what was lost"))]) + "\n"
