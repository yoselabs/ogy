"""One answer verb for a single choice or the ordered choices of a displayed review."""

from __future__ import annotations

from typing import Annotated, Literal
lazy from pathlib import Path

import any_yaml
import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.command_output import Out, plain_value, print_findings, read_batch
from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import contain_batch, execute, locate
from ogy.events import speaker
from ogy.review.impact import round_text
from ogy.review.stays_out import switched_stories
from ogy.write.answers import answer_batch
from ogy.write.look_at_main import answered_on_main
lazy from ogy.entries.model import Value
lazy from ogy.storage.snapshot import Snapshot
lazy from ogy.storage.storage import StorageBaseline

__all__ = ["NAME", "Answer"]

NAME = "answer"


def answer(
    out: Out,
    snapshot: Snapshot,
    directory: Path,
    *,
    decision: str | None,
    option: str | None,
    batch: Path | None,
    seen: str,
    said: str,
    where: str,
    fills: str | None,
    until: str | None,
    note: str | None,
    delegated: str | None,
    by: Literal["owner", "agent"] | None,
    name: str | None,
) -> int:
    try:
        records: Value
        if batch is not None:
            records = read_batch(snapshot, batch)
        else:
            choice: dict[str, Value] = {"decision": decision, "fills": plain_value(fills) if fills is not None else {}}
            if option is not None:
                choice["option"] = option
            if until is not None:
                choice["until"] = until
            if note is not None:
                choice["note"] = note
            records = [choice]
        look = answered_on_main(snapshot, records)
        out.write(look.text)
        if look.refused:
            return 3
        result = answer_batch(
            directory,
            records,
            seen,
            said=said,
            where=where,
            by=speaker.resolve(by),
            delegated=delegated,
            name=name,
            repository=snapshot.repository,
            known=snapshot,
        )
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        hint = "; quote the date in --file" if "unsupported YAML value: date" in str(error) else ""
        out.write(f"invalid answer: {error}{hint}\n")
        return 3
    print_findings(result.findings, out)
    if not result.can_save:
        return 3
    out.write("answers saved atomically\n")
    if result.snapshot is not None:
        for event in result.snapshot.history.events.values():
            if event.text("operation") == "answer" and event.child("receipt").text("meaning") == seen:
                who = f" by {event.text('name')}" if event.has("name") else ""
                out.write(f"Recorded {event.child('choice').text('decision')}{who}: {event.text('said')}\n")
        with snapshot.trusted_index() as before, result.snapshot.trusted_index() as after:
            out.write("".join(f"{story}\n" for story in switched_stories(before, after)))
            if line := round_text(before, after):
                out.write(line + "\n")
    return 0


def usage(
    *, file: Path | None, decision: str | None, option: str | None, fills: str | None, until: str | None, note: str | None
) -> str | None:
    if file is not None:
        if decision is not None or option is not None or fills is not None:
            return "--file cannot be combined with a single choice or --fills"
        if until is not None or note is not None:
            return "--file cannot be combined with --until or --note; file records carry their own"
    elif not decision or (not option and until is None):
        return "ambiguous reply: name a decision and option (none needed with --until), or use --file for an ordered review batch"
    return None


class Answer:
    @verbs.write(destructive=True, idempotent=False, open_world=False)
    def answer(
        self,
        directory: Annotated[Path, POSITIONAL, Field(description="the directory of entries to answer in")],
        decision: Annotated[str | None, POSITIONAL, Field(description="the decision to answer")] = None,
        option: Annotated[str | None, POSITIONAL, Field(description="chosen option; optional with until")] = None,
        *,
        seen: Annotated[str, Field(description="display fingerprint printed by review or focused show")],
        file: Annotated[Path | None, Field(description="YAML/JSON choices: decision, option, fills, said, until, note")] = None,
        said: Annotated[str, Field(description="live paraphrase; required for each choice here or in --file")] = "",
        where: Annotated[str, Field(description="session identity, or explicit unknown")] = "unknown",
        fills: Annotated[str | None, Field(description="YAML/JSON fill-name mapping for a single choice")] = None,
        until: Annotated[str | None, Field(description="postpone: date or time, <=2 days on")] = None,
        note: Annotated[str | None, Field(description="hedge or qualification for a single choice")] = None,
        delegated: Annotated[str | None, Field(description="displayed grant event permitting an agent answer")] = None,
        by: Annotated[Literal["owner", "agent"] | None, Field(description="who answered; omitted: agent")] = None,
        name: Annotated[str | None, Field(description="person's name; default git user.name")] = None,
    ) -> verbs.Outcome:
        """Answer a displayed decision or ordered review batch atomically."""
        target = verbs.shared()
        if message := usage(file=file, decision=decision, option=option, fills=fills, until=until, note=note):
            raise UsageRefusedError(message)
        if (target.rev or ".") != ".":
            message = "only the working copy can be answered"
            raise UsageRefusedError(message)
        batch = contain_batch(target, directory, file)
        where_to = locate(target, directory)

        def run(out: Out, snapshot: Snapshot, baseline: StorageBaseline | None) -> int:
            del baseline
            return answer(
                out,
                snapshot,
                where_to,
                decision=decision,
                option=option,
                batch=batch,
                seen=seen,
                said=said,
                where=where,
                fills=fills,
                until=until,
                note=note,
                delegated=delegated,
                by=by,
                name=name,
            )

        return execute(target, where_to, run, hint=speaker.hint(by))
