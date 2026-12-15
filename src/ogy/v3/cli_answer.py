"""One answer verb for a single choice or the ordered choices of a displayed review."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.v3 import speaker
from ogy.v3.answers import answer_batch
from ogy.v3.git_reader import repository_root
from ogy.v3.snapshot import require_contained
lazy from ogy.v3.model import Value

if TYPE_CHECKING:
    import argparse

    from ogy.v3.snapshot import Snapshot
    from ogy.v3.storage import StorageBaseline

NAME = "answer"
BASELINE = False
RECORDS_ANSWERS = True
HELP = "answer a displayed decision or ordered review batch atomically (reply is merged here)"


def configure_speaker(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(speaker.FLAG, choices=speaker.CHOICES, help="explicit answer speaker; omission records the agent")


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("directory", type=Path)
    parser.add_argument("decision", nargs="?")
    parser.add_argument("option", nargs="?")
    parser.add_argument("--file", type=Path, help="YAML/JSON ordered choices: decision, option, optional fills, said, condition and note")
    parser.add_argument("--seen", required=True, help="display fingerprint printed by review or focused show")
    parser.add_argument("--said", default="", help="live paraphrase; required for each choice here or in --file")
    parser.add_argument("--where", default="unknown", help="session identity, or explicit unknown")
    parser.add_argument("--fills", help="YAML/JSON fill-name mapping for a single choice")
    parser.add_argument("--pending", action="store_true", help="record a conditional choice without activating effects")
    parser.add_argument("--note", help="hedge or qualification for a single choice")
    parser.add_argument("--delegated", help="displayed grant event permitting an agent answer")


def static(args: argparse.Namespace) -> str | None:
    del args
    return None


def normalize(args: argparse.Namespace) -> str | None:
    if args.file is not None:
        if args.decision is not None or args.option is not None or args.fills is not None:
            return "--file cannot be combined with a single choice or --fills"
        if args.pending or args.note is not None:
            return "--file cannot be combined with --pending or --note; file records carry their own"
    elif not args.decision or not args.option:
        return "ambiguous reply: name a decision and option, or use --file for an ordered review batch"
    if args.rev != ".":
        return "only the working copy can be answered"
    return None


def invoke(snapshot: Snapshot, args: argparse.Namespace, baseline: StorageBaseline | None = None) -> int:
    del baseline
    choices: Value
    try:
        if args.file is not None:
            if snapshot.repository is not None:
                require_contained(args.file, repository_root(snapshot.repository).resolve())
            choices = cast("Value", any_yaml.load_plain(args.file.read_text(encoding="utf-8")))
        else:
            fills = cast("Value", any_yaml.load_plain(args.fills)) if args.fills is not None else {}
            choice: dict[str, Value] = {"decision": args.decision, "option": args.option, "fills": fills}
            if args.pending:
                choice["condition"] = "pending"
            if args.note is not None:
                choice["note"] = args.note
            choices = [choice]
        by = speaker.resolve(args.by)
        result = answer_batch(
            args.directory,
            choices,
            args.seen,
            said=args.said,
            where=args.where,
            by=by,
            delegated=args.delegated,
            repository=snapshot.repository,
        )
    except (OSError, UnicodeError, ValueError, any_yaml.YAMLError) as error:
        sys.stdout.write(f"invalid answer: {error}\n")
        return 3
    for finding in result.findings:
        sys.stdout.write(finding.line() + finding.details() + "\n")
    if not result.can_save:
        return 3
    sys.stdout.write("answers saved atomically\n")
    if result.snapshot is not None:
        for event in result.snapshot.history.events.values():
            if event.text("operation") == "answer" and event.child("receipt").text("meaning") == args.seen:
                sys.stdout.write(f"Recorded {event.child('choice').text('decision')}: {event.text('said')}\n")
    return 0
