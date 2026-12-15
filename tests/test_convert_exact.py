"""The exactness rule of the v1 -> v3 converter's inventory (PR 93 round 8): a leaf is found at its own exact place or listed by name.

Each case is a damage Astra's recheck reproduced, which a looser inventory passed: the output keeps its claims (identity rows, events)
while a value changes or disappears. The inventory must name the exact identity that lost it."""

lazy from collections.abc import Callable
lazy from pathlib import Path

import pytest
from tests.convert_inventory import Accounts
from tests.test_convert import small
from tests.test_convert_inputs import built, copy_of_the_fixture, inventory_gaps, step_outcome
from tests.test_convert_review import removal, workflow

from ogy.convert import convert_kb
from ogy.convert.removed import event_key
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import record_data, validate_entry
lazy from ogy.convert.model import Conversion

TOOL = "product/lending/entity/tool/attribute/"
FEES = "product/lending/decision/fee-rounding/option/"
SEND = "product/lending/workflow/notify/step/send/case/"


def swap_facts(conversion: Conversion) -> None:
    facts = conversion.entries["term/tool"]["facts"]
    facts["out"]["says"], facts["parts"]["says"] = facts["parts"]["says"], facts["out"]["says"]  # type: ignore[index]


def swap_sources(conversion: Conversion) -> None:
    notify, borrow = conversion.entries["flow/notify"], conversion.entries["flow/borrow"]
    notify["src"], borrow["src"] = borrow["src"], notify["src"]


def option(conversion: Conversion, decision: str, key: str) -> dict[str, object]:
    return next(o for o in conversion.entries[decision]["options"] if o["id"] == key)  # type: ignore[index, union-attr]


def redirect_deletion(conversion: Conversion) -> None:
    sets = option(conversion, "decision/fee-rounding", "down")["sets"]
    sets["decision/agent-decides-fee-details"] = sets.pop("decision/fees-round-up")  # type: ignore[index]


@pytest.mark.parametrize(
    ("name", "damage", "gaps"),
    [
        ("swapped descriptions", swap_facts, {TOOL + "out", TOOL + "parts"}),
        ("swapped sources", swap_sources, {"product/lending/workflow/notify", "product/lending/workflow/borrow"}),
        (
            "a proposal that chooses another option",
            lambda c: c.entries["decision/mailer"]["proposal"].update(chose="service"),  # type: ignore[union-attr]
            {"software/lending/decision/mailer/proposal"},
        ),
        ("a whole patch deleted", lambda c: option(c, "decision/fee-rounding", "up").pop("sets"), {FEES + "up"}),
        ("a guard that vanished", lambda c: step_outcome(c, "ok").pop("when"), {SEND + "ok"}),
        ("a null deletion deleted", lambda c: option(c, "decision/fee-rounding", "down").pop("sets"), {FEES + "down"}),
        ("a null deletion aimed at another decision", redirect_deletion, {FEES + "down"}),
    ],
)
def test_the_inventory_names_the_exact_identity_that_lost_a_value(
    tmp_path: Path, name: str, damage: Callable[[Conversion], object], gaps: set[str]
) -> None:
    conversion, root = built(tmp_path, name.replace(" ", "-"))
    damage(conversion)
    assert gaps & inventory_gaps(conversion, root), name


def test_a_guard_that_reads_like_the_completion_does_not_stand_in_for_it(tmp_path: Path) -> None:
    root = copy_of_the_fixture(tmp_path, "kb")
    notify = next((root / "docs/kb").rglob("notify.yml"))
    notify.write_text(notify.read_text().replace("the mail relay accepted the message", "The message went out."))
    conversion = convert_kb(root / "docs/kb")
    assert inventory_gaps(conversion, root) == set()
    ok, other = step_outcome(conversion, "ok"), step_outcome(conversion, "otherwise")
    ok["to"], other["to"] = other["to"], ok["to"]
    assert {SEND + "ok", SEND + "otherwise"} <= inventory_gaps(conversion, root)


# -- removals: the event of the item itself, the part inside it, the instant and the destination it kept -----------------------


def pets(tmp_path: Path) -> tuple[Conversion, Path]:
    owner = {"says": "A pet.", "states": {"live": {"says": "Lives."}}}
    parent = {"address": "product/shop/entity/pet", "key": "states", "position": 0}
    one = removal(
        "product/shop/entity/pet/state/first", "state", "2026-11-18T10:00:00+00:00", parent=parent, snapshot={"says": "The first."}
    )
    two = removal(
        "product/shop/entity/pet/state/second", "state", "2026-11-19T10:00:00+00:00", parent=parent, snapshot={"says": "The second."}
    )
    kb = small(
        tmp_path / "repo" / "docs", {"product/shop/entity/pet.yml": owner, "product/shop/removed.yml": {"format": 1, "items": [one, two]}}
    )
    return convert_kb(kb), kb.parents[1]


def refinger(conversion: Conversion, old: str) -> None:
    """Hash a changed retained content again and point every event at the new fingerprint, as a forger would."""
    content = conversion.content.pop(old)
    new = fingerprint(record_data(validate_entry(content)))
    conversion.content[new] = content
    for event in conversion.events.values():
        for side in ("before", "after"):
            for key, print_ in event[side].items():  # type: ignore[union-attr]
                if print_ == old:
                    event[side][key] = new  # type: ignore[index]


def event_of(conversion: Conversion, root: Path, ident: str) -> dict[str, object]:
    ledger = Accounts(conversion, root).ledgers[f"product/shop/entity/pet/state/{ident}"]
    return conversion.events[event_key(ledger)]  # type: ignore[arg-type]


def retained_before(conversion: Conversion, root: Path, ident: str) -> tuple[str, dict[str, object]]:
    print_ = event_of(conversion, root, ident)["before"]["term/pet"]  # type: ignore[index]
    return print_, conversion.content[print_]  # type: ignore[return-value]


def test_removals_of_two_parts_of_one_entry_are_honest(tmp_path: Path) -> None:
    conversion, root = pets(tmp_path)
    assert inventory_gaps(conversion, root) == set()


def test_deleting_the_later_event_is_a_gap_even_when_the_earlier_one_reaches_the_live_entry(tmp_path: Path) -> None:
    conversion, root = pets(tmp_path)
    second = event_of(conversion, root, "second")
    del conversion.events[event_key(Accounts(conversion, root).ledgers["product/shop/entity/pet/state/second"])]  # type: ignore[arg-type]
    conversion.content.pop(second["before"]["term/pet"], None)  # type: ignore[index]
    first = event_of(conversion, root, "first")
    first["after"]["term/pet"] = fingerprint(record_data(validate_entry(conversion.entries["term/pet"])))  # type: ignore[index]
    assert inventory_gaps(conversion, root) == {"product/shop/entity/pet/state/second"}


def test_a_snapshot_changed_and_hashed_again_is_a_gap_for_that_part_alone(tmp_path: Path) -> None:
    conversion, root = pets(tmp_path)
    print_, content = retained_before(conversion, root, "second")
    content["states"]["second"]["says"] = "Something else."  # type: ignore[index]
    refinger(conversion, print_)
    assert "product/shop/entity/pet/state/second" in inventory_gaps(conversion, root)


def test_swapping_a_retained_body_with_a_stranger_in_the_same_entry_is_a_gap(tmp_path: Path) -> None:
    conversion, root = pets(tmp_path)
    print_, content = retained_before(conversion, root, "first")
    states = content["states"]
    states["first"]["says"], states["live"]["says"] = states["live"]["says"], states["first"]["says"]  # type: ignore[index]
    refinger(conversion, print_)
    assert "product/shop/entity/pet/state/first" in inventory_gaps(conversion, root)


def test_swapped_removal_instants_are_gaps_for_both_items(tmp_path: Path) -> None:
    conversion, root = pets(tmp_path)
    first, second = event_of(conversion, root, "first"), event_of(conversion, root, "second")
    first["at"], second["at"] = second["at"], first["at"]
    assert {"product/shop/entity/pet/state/first", "product/shop/entity/pet/state/second"} <= inventory_gaps(conversion, root)


def test_a_retained_case_that_leads_elsewhere_is_a_gap_while_a_live_sibling_holds_the_destination(tmp_path: Path) -> None:
    flow = {
        **workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}}),
        "ends": {"done": {"says": "Done."}, "failed": {"says": "Failed."}},
    }
    parent = {"address": "product/shop/workflow/checkout/step/pay", "key": "cases", "position": 0}
    case = removal(
        "product/shop/workflow/checkout/step/pay/case/locked",
        "case",
        "2026-11-20T10:00:00+00:00",
        parent=parent,
        snapshot={"label": "Locked", "then": "done"},
    )
    kb = small(
        tmp_path / "repo" / "docs", {"product/shop/workflow/checkout.yml": flow, "product/shop/removed.yml": {"format": 1, "items": [case]}}
    )
    conversion, root = convert_kb(kb), kb.parents[1]
    assert inventory_gaps(conversion, root) == set()
    print_ = next(p for p, c in conversion.content.items() if c["id"] == "checkout")
    outcomes = conversion.content[print_]["steps"][0]["outcomes"]  # type: ignore[index, call-overload]
    locked = next(o for o in outcomes if o["id"] == "locked")  # type: ignore[attr-defined, union-attr]
    locked["to"] = {"complete": "Failed."}
    refinger(conversion, print_)
    assert "product/shop/workflow/checkout/step/pay/case/locked" in inventory_gaps(conversion, root)


def test_a_removed_case_names_its_losses_from_the_whole_entry_like_a_live_one(tmp_path: Path) -> None:
    flow = {**workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}})}
    parent = {"address": "product/shop/workflow/checkout/step/pay", "key": "cases", "position": 0}
    snapshot = {"label": "Locked", "when": {"text": "locked", "reads": ["product/shop/entity/nothing"]}, "then": "done"}
    case = removal(
        "product/shop/workflow/checkout/step/pay/case/locked", "case", "2026-11-20T10:00:00+00:00", parent=parent, snapshot=snapshot
    )
    kb = small(
        tmp_path / "repo" / "docs", {"product/shop/workflow/checkout.yml": flow, "product/shop/removed.yml": {"format": 1, "items": [case]}}
    )
    names = {loss.name for loss in convert_kb(kb).losses if loss.v1 == "product/shop/workflow/checkout"}
    assert "steps.pay.cases.locked.when.reads" in names
