"""What each command runs and prints: one `ogy.ops` call, then lines for a person or, with `wire`, a table or record for an agent.
Every write that writes entries (put, answer, reply, move) prints each work item on the entries it wrote, then the do-now line.

Built here: decision software/writes/decision/write-prints-all-owed.
"""

import contextlib
import sys
from typing import Protocol
lazy import argparse

from any_file import PathEscapeError, resolve_within

from ogy import agenthooks, confirm, hookedit, hookowed, ops, put, render, stamping, statement, wire
from ogy.asked import asked_before
from ogy.kindreasons import unreasoned
from ogy.model import home_of
from ogy.nextwork import addresses_in, now, owed
from ogy.ownerwords import hints
from ogy.tracker import items_json
from ogy.verdict import RefusalError, Verdict
from ogy.workcause import typed, work_class
lazy from ogy.target import Target

type Result = tuple[int, list[str]]


class Handler(Protocol):
    """One command: what it runs and prints; `agent` asks for tables and records instead of lines for a person."""

    def __call__(self, target: Target, args: argparse.Namespace, /, *, agent: bool) -> Result: ...


def _check(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_check(target, args.base, landing=args.landing, area=args.area)
    if agent:  # a table stays a table; `status` carries the count
        return done.verdict, wire.findings(done.value)
    return done.verdict, [*render.render_findings(done.value), *render.waiting_line(ops.run_waiting(target, args.area))]


def _hook(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_hook(target, args.name, sys.stdin.read() if args.name == "pre-push" else "")
    lines: list[str] = []
    for update, found in done.value:
        lines += [f"{'land' if update.land else 'check'} {update.ref} at {update.rev[:12]}", *render.render_findings(found)]
    return done.verdict, lines


def _agent_hook(target: Target, args: argparse.Namespace, **_: object) -> Result:
    """Always OK: an agent hook never fails a session; `prompt` prints nothing, so the prompt reaches the agent unchanged."""
    payload = sys.stdin.read()
    if args.event == "prompt":
        with contextlib.suppress(OSError, RefusalError):
            agenthooks.log_prompt(target.repo, payload)
        return Verdict.OK, []
    if args.event == "edit":
        return Verdict.OK, hookedit.lines(target, payload)
    return Verdict.OK, hookowed.start_lines(target) if args.event == "start" else hookowed.stop_lines(target, payload)


def _status(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_status(target, args.area, with_coverage=args.coverage)
    return done.verdict, wire.status(done.value) if agent else render.render_status(done.value)


def _show(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_show(target, args.address)
    return done.verdict, wire.show(done.value) if agent else render.render_show(done.value)


def _find(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_find(
        target, args.words, args.kind, args.area, state="removed" if args.removed else args.state, parent=args.parent, cites=args.cites
    )
    return done.verdict, wire.entries(done.value) if agent else render.render_found(done.value)


def _anchors(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_anchors(target, args.file)
    return done.verdict, wire.anchors(done.value) if agent else render.render_anchors(done.value)


def _impact(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_impact(target, args.address)
    return done.verdict, wire.impact(done.value) if agent else render.render_impact(done.value)


def _diagram(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_diagram(target, args.address)
    return done.verdict, done.value


def _export(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_export(target, args.out)
    return done.verdict, [f"wrote {done.value}", f"open {done.value.resolve().as_uri()}"]


def _diff(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_diff(target, args.before, args.after)
    return done.verdict, wire.diff(done.value) if agent else render.render_diff(done.value)


def _work(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    if args.held and not args.tracker:
        return Verdict.USAGE, ["usage: ogy work --held goes with --tracker"]
    if args.tracker:  # always the whole list: a scoped one would make every item outside it look gone
        if args.area is not None:
            return Verdict.USAGE, ["usage: ogy work --tracker takes no area: a runner reads the whole work left"]
        listed = ops.run_tracker(target, frozenset(args.held))
        return listed.verdict, items_json(listed.value)
    if args.area is not None and (found := ops.run_brief(target, args.area)) is not None:  # one entry's address: its brief
        return found.verdict, wire.brief(found.value) if agent else render.render_brief(found.value)
    loaded = target.read()
    done = ops.run_work(target, args.area, loaded)
    whole = done.value if args.area is None else ops.run_work(target, None, loaded).value
    doing = now(target, args.area, loaded, whole)
    if agent:  # the agents' table stays flat: the cause is for a person to read
        table = wire.work(done.value, [work_class(loaded[1], item) for item in done.value])
        return done.verdict, [*table, *wire.do_now(doing)]
    return done.verdict, [*render.render_work(done.value, typed(loaded[1], done.value)), *render.render_do_now(doing)]


def _review(target: Target, args: argparse.Namespace, **_: object) -> Result:
    asked = ops.run_review(target, everything=args.all, area=args.area, source_of=args.source, page=args.page)
    lines = render.render_review_md(asked.value) if args.md else render.render_review(asked.value)
    return asked.verdict, [*lines, *asked.value.held]


def _dropped(target: Target, _: argparse.Namespace, *, agent: bool) -> Result:
    done = ops.run_dropped(target)
    return done.verdict, wire.dropped(done.value) if agent else render.render_dropped(done.value)


def _glossary(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_glossary(target, args.area)
    return done.verdict, done.value or ["no terms"]


def _history(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_history(target, args.address, args.limit)
    return done.verdict, render.render_history(done.value)


def _kinds(target: Target, args: argparse.Namespace, **_: object) -> Result:
    if args.unreasoned:
        found = unreasoned(target.kinds())
        return Verdict.OK, found or ["every kind and field names its reason"]
    done = ops.run_kinds(target, args.kind, with_readers=args.readers, as_map=args.map)
    return done.verdict, done.value


def _remove(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_remove(target, args.address, args.why, args.to)
    item = done.value.item
    if not done.value.recorded:
        return done.verdict, [f"removed {item.id} (fingerprint {item.hash}); not recorded: the base never had it (Git keeps it)"]
    return done.verdict, [f"removed {item.id} (fingerprint {item.hash}); recorded in {home_of(item.id, target.kinds())}/removed.yml"]


def _move(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_move(target, args.address, args.area)
    return done.verdict, [str(done.value), *owed(target, [str(done.value.new)])]


def _migrate(target: Target, _: argparse.Namespace, **__: object) -> Result:
    done = ops.run_migrate(target)
    return done.verdict, done.value.lines()


def _put(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    if args.file == "-" and agent:  # over MCP stdin is the protocol, not the caller's text
        raise ops.WriteRefusedError(["--file - reads standard input, which an MCP tool cannot: pass the records"])
    path = target.repo
    if args.file and args.file != "-":
        try:
            path = resolve_within(target.repo, args.file)
        except PathEscapeError as error:
            message = "file must stay inside the repository (including symlink targets)"
            raise ops.WriteRefusedError(message) from error
    texts = [*args.records, *([sys.stdin.read() if args.file == "-" else path.read_text(encoding="utf-8")] if args.file else [])]
    records = put.read_records(texts)
    done = ops.run_put(target, records, args.why, dry_run=args.dry_run)
    if args.dry_run:
        return done.verdict, [
            *(f"would {'add' if item.created else 'change'} {item.address}" for item in done.value),
            *hints(target.kinds(), records),
            "dry run: every check passed; nothing was written",
        ]
    added = asked_before(target, (item.address for item in done.value if item.created))
    lines = [*(str(item) for item in done.value), *added, *hints(target.kinds(), records)]
    return done.verdict, [*lines, *owed(target, (str(item.address) for item in done.value))]


def _answer(target: Target, args: argparse.Namespace, **_: object) -> Result:
    done = ops.run_answer(
        target,
        args.decision,
        args.option,
        args.said,
        args.where,
        at=args.at,
        note=args.note,
        delegated=args.delegated,
        decided=args.decided,
        follow=args.follow,
        require_decided=True,
        seen=args.seen,
    )
    return done.verdict, [
        f"{done.value.decision}: answered {done.value.option}",
        *(f"set {text}" for text in done.value.changed),
        *(f"removed {text}" for text in done.value.removed),
        *owed(target, [str(done.value.decision), *done.value.changed]),
    ]


def _reply(target: Target, args: argparse.Namespace, *, agent: bool) -> Result:
    if agent and args.round is None:  # an agent names the round it means; only a person at a terminal may take the newest
        raise ops.WriteRefusedError(["name the round: --round <id> (the id is printed by `review`)"])
    done = ops.run_reply(target, args.text, args.said, args.where, at=args.at, round_id=args.round, note=args.note)
    return done.verdict, [
        *done.value.applied,
        *(f"refused {line}" for line in done.value.refused),
        *owed(target, addresses_in(done.value.applied)),
    ]


def _stamp(target: Target, args: argparse.Namespace, **_: object) -> Result:
    """A test report writes built lines; an address with --seen states a change (every statement is listed by `dropped`)."""
    if [args.report is not None, args.address is not None, args.confirm is not None].count(True) != 1:
        return Verdict.USAGE, [
            "usage: ogy stamp --report <file>",
            "or: ogy stamp --confirm <address> --seen <hash> --where <who>",
            "or: ogy stamp <address> --seen <hash> --did|--nothing <words> --where <who>",
        ]
    if args.confirm is not None:
        if args.seen is None or args.where is None:
            return Verdict.USAGE, ["usage: ogy stamp --confirm <address> takes --seen <hash> and --where <who>"]
        return Verdict.OK, confirm.confirm(target, args.confirm, seen=args.seen, where=args.where)
    if args.report is not None:
        try:
            path = resolve_within(target.repo, args.report)
        except PathEscapeError:
            path = None
        if path is None or not path.is_file():
            return Verdict.USAGE, [f"usage: --report names a file inside the repository: {args.report}"]
        done = stamping.stamp_passed(target, path.read_text(encoding="utf-8"))
        return done.verdict, done.lines()
    return _statement(target, args)


def _statement(target: Target, args: argparse.Namespace) -> Result:
    """`ogy stamp <address> --seen <hash> --did|--nothing <words> --where <who>`."""
    flags = {statement.DID: args.did, statement.NOTHING: args.nothing}
    given = [flag for flag, words in flags.items() if words is not None]
    if len(given) != 1 or args.seen is None or args.where is None:
        return Verdict.USAGE, ["usage: a statement takes --seen, --where and exactly one of --did, --nothing"]
    line = statement.state(
        target, args.address, seen=args.seen, flag=given[0], said=flags[given[0]], where=args.where, at=args.at, via=args.via
    )
    return Verdict.OK, [f"{args.address}: stated {given[0]} (`ogy dropped` lists it to the owner)", *statement.listed({args.address: line})]


HANDLERS: dict[str, Handler] = {
    "check": _check,
    "hook": _hook,
    "agent-hook": _agent_hook,
    "anchors": _anchors,
    "status": _status,
    "show": _show,
    "find": _find,
    "impact": _impact,
    "diagram": _diagram,
    "serve": _export,
    "diff": _diff,
    "work": _work,
    "review": _review,
    "dropped": _dropped,
    "glossary": _glossary,
    "history": _history,
    "kinds": _kinds,
    "remove": _remove,
    "move": _move,
    "migrate": _migrate,
    "put": _put,
    "answer": _answer,
    "reply": _reply,
    "stamp": _stamp,
}
