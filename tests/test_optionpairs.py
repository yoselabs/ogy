"""Two options of one decision differ in what they set or delegate (rule software/writes/rule/options-set-different-values): a put
writing a pair that does the same is refused; null-only pairs, a pair differing in `delegates` and a re-ask repeating the answer
in force are allowed; a pair already standing is work on its decision, never a finding, and blocks no other write."""

import json
lazy from collections.abc import Mapping
lazy from pathlib import Path

from tests.test_writes import w
from tests.v1_fixtures import REASON, seen

from ogy import cli, ops
from ogy.target import Target

WHY, GOAL = "product/app/decision/why", "product/app/goal/share"
SHARE = {GOAL: {"says": "Neighbours share tools.", "because": ["unknown"]}}
NO = {GOAL: None}


def option(label: str, sets: object, **more: object) -> dict[str, object]:
    return {"label": label, "decided": f"Tools are lent: {label.lower()}.", "sets": sets, **more}


def ask(repo: Path, options: Mapping[str, object], chose: str = "a") -> tuple[int, list[str]]:
    decision = {
        "address": WHY,
        "because": [REASON],
        "question": "Why lend tools?",
        "options": options,
        "proposal": {"chose": chose, "why": "w"},
    }
    return w(repo, "put", json.dumps([decision, {"address": GOAL, **SHARE[GOAL]}]))


def test_a_put_writing_two_options_that_set_the_same_is_refused(repo: Path) -> None:
    code, lines = ask(repo, {"a": option("Neighbours share", SHARE), "b": option("They share tools", SHARE)})
    assert code == cli.REFUSED, lines
    assert f"{WHY}/option/a sets and delegates what b does" in " ".join(lines), lines
    assert not (repo / "docs/kb/product/app/decision/why.yml").exists()


def test_options_that_differ_in_what_they_delegate_or_only_say_no_are_allowed(repo: Path) -> None:
    area, shared = "product/app/area/app", "product/shared/area/shared"
    options = {
        "a": option("Neighbours share, the agent answers shared", SHARE, delegates=[shared]),
        "b": option("Neighbours share, the agent answers the area", SHARE, delegates=[area]),
        "no": option("No", NO),
        "later": option("Not now", NO),
    }
    code, lines = ask(repo, options)
    assert code == cli.OK, lines


def test_a_re_ask_may_repeat_the_answer_in_force(repo: Path) -> None:
    assert ask(repo, {"a": option("Neighbours share", SHARE), "no": option("No", NO)})[0] == cli.OK
    code, lines = w(repo, "answer", WHY, "a", "--said", "Share", "--where", "ai:claude/1", "--seen", seen(repo, WHY))
    assert code == cli.OK, lines
    reworded = {"address": f"{WHY}/option/again", **option("Neighbours share their tools", SHARE)}
    proposal = {"address": f"{WHY}/proposal", "chose": "again", "why": "reworded", "seen": seen(repo, f"{WHY}/proposal")}
    code, lines = w(repo, "put", json.dumps([reworded, proposal]))
    assert code == cli.OK, lines
    twin = {"address": f"{WHY}/option/twin", **option("They share tools", SHARE)}  # repeats `again`, which is not in force
    code, lines = w(repo, "put", json.dumps([twin]))
    assert code == cli.REFUSED, lines
    assert f"{WHY}/option/twin sets and delegates what again does" in " ".join(lines), lines


def test_a_pair_already_standing_is_work_and_blocks_no_other_write(repo: Path) -> None:
    """Answered wording stays: a pair written before the rule is work on its decision, and `ogy check` stays clean."""
    (repo / "docs/kb/product/app/decision").mkdir(parents=True)
    sets = "{product/app/goal/share: {says: Neighbours share., because: [unknown]}}"
    (repo / "docs/kb/product/app/decision/why.yml").write_text(
        f"question: Why lend tools?\noptions:\n  a: {{label: Share, sets: {sets}}}\n  b: {{label: Lend, sets: {sets}}}\n"
        "  c: {label: Keep, sets: {product/app/goal/share: null}}\n"
        "proposal: {chose: a, why: w}\nanswers: [{chose: c, said: Keep, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}]\n"
    )
    assert w(repo, "check")[0] == cli.OK
    owed = [item for item in ops.run_work(Target(repo)).value if str(item.status) == "same effect"]
    assert [(item.address, item.note) for item in owed] == [(WHY, "options a and b set and delegate the same: ask again with one of them")]
    code, lines = w(repo, "put", json.dumps({"address": "product/app/actor/lender", "says": "A member who lends.", "nature": "human"}))
    assert code == cli.OK, lines
