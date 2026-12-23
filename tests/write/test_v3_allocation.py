"""Candidate identity allocation through the ordinary put preview (ogy-oweq)."""

import runpy
import sys
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import cast

import any_yaml
import pytest
from tests.v3_records import load_fixture

from ogy.adapters.cli import run
from ogy.check.checks import check
from ogy.effective.candidates import option_snapshot
from ogy.entries.model import Record, Value, literal_data, record_data, same_literal
from ogy.entries.values import Unresolved
from ogy.review.inspections import fingerprint
from ogy.storage.snapshot import Snapshot, read_entry
from ogy.write.transactions import preview_batch


def test_equivalent_semantic_unknowns_seed_one_anonymous_identity():
    """ogy-ul5v round 4: Mixed spellings of identical anonymous steps require explicit ids."""
    steps: list[Value] = [{"does": "Work.", "who": value} for value in ("unknown", Unresolved.UNKNOWN)]
    first, second = [preview_batch(Snapshot(), [{"address": "flow/f", "create": {"area": "work", "steps": [step]}}]) for step in steps]
    assert first.snapshot is not None and second.snapshot is not None
    assert first.snapshot.entries == second.snapshot.entries
    pair = preview_batch(Snapshot(), [{"address": "flow/f", "create": {"area": "work", "steps": steps}}])
    assert pair.snapshot is None and any(f.check == "R1" and "explicit ids" in f.text for f in pair.findings)
    for index, step in enumerate(steps):
        assert isinstance(step, dict)
        step["id"] = f"step-{index}"
    assert preview_batch(Snapshot(), [{"address": "flow/f", "create": {"area": "work", "steps": steps}}]).snapshot is not None


def bootstrap():
    return [
        {"address": "area/constitution", "create": {"area": "constitution", "says": "Principles."}},
        {"address": "area/work", "create": {"area": "work", "says": "Work."}},
        {"address": "actor/service", "create": {"area": "work", "nature": "program"}},
        {
            "address": "flow/job",
            "create": {
                "area": "work",
                "because": "unknown",
                "steps": [
                    {
                        "who": "actor/service",
                        "does": "Start work.",
                        "outcomes": [
                            {"label": "Done", "to": {"complete": "Work delivered."}},
                            {"label": "Failed", "to": "unknown"},
                        ],
                    },
                    {"who": "actor/service", "does": "Inspect work."},
                ],
            },
        },
        {
            "address": "decision/policy",
            "create": {
                "area": "work",
                "because": "unknown",
                "options": [
                    {"label": "Keep", "sets": {"flow/job": {"says": "Do the work."}}},
                    {"label": "Wait", "sets": {}},
                ],
            },
        },
    ]


def test_bootstrap_resolves_same_batch_creations_without_mutation():
    """Given an empty base, when put previews forward references, all creations resolve together."""
    batch = list(reversed(bootstrap()))
    before = deepcopy(batch)
    source = Snapshot()
    result = preview_batch(source, batch)
    assert result.snapshot is not None
    assert not [f for f in result.findings if f.check in {"R1", "R2", "R3", "C1"}]
    assert record_data(result.snapshot.entries["decision/policy"].options()[0])["sets"] == {"flow/job": {"says": "Do the work."}}
    assert batch == before and not source.entries and not result.can_save


@pytest.mark.parametrize("group", ["steps", "outcomes", "options", "members"])
def test_reordering_before_and_after_allocation_preserves_ids(group):
    """Given anonymous creations, when their lists reorder, allocated and retained ids stay stable."""
    batch = bootstrap()
    first = preview_batch(Snapshot(), batch)
    assert first.snapshot is not None
    changed = deepcopy(batch)
    if group == "members":
        changed.reverse()
    elif group == "options":
        changed[4]["create"][group].reverse()
    elif group == "steps":
        changed[3]["create"][group].reverse()
    else:
        changed[3]["create"]["steps"][0][group].reverse()
    second = preview_batch(Snapshot(), changed)
    assert second.snapshot is not None
    for address, entry in first.snapshot.entries.items():
        other = second.snapshot.entries[address]
        for field in ("steps", "options"):
            key = "does" if field == "steps" else "label"
            assert {r.text(key): r.text("id") for r in entry.records(field)} == {r.text(key): r.text("id") for r in other.records(field)}
        for step in entry.records("steps"):
            peer = next(r for r in other.records("steps") if r.text("id") == step.text("id"))
            assert {r.text("label"): r.text("id") for r in step.records("outcomes")} == {
                r.text("label"): r.text("id") for r in peer.records("outcomes")
            }
    entry = second.snapshot.entries["flow/job"]
    steps: list[Value] = [record_data(step) for step in reversed(entry.records("steps"))]
    patched = preview_batch(second.snapshot, [{"address": "flow/job", "patch": {"steps": steps}}])
    assert patched.snapshot is not None
    assert patched.snapshot.entries["flow/job"].records("steps")[0].text("id") == entry.records("steps")[-1].text("id")


def test_sparse_patch_preserves_omitted_fields_after_allocation():
    """Given allocated steps, when only prose changes, every omitted field and id survives."""
    initial = preview_batch(Snapshot(), bootstrap())
    assert initial.snapshot is not None
    original = record_data(initial.snapshot.entries["flow/job"])
    result = preview_batch(initial.snapshot, [{"address": "flow/job", "patch": {"says": "New description."}}])
    assert result.snapshot is not None
    assert record_data(result.snapshot.entries["flow/job"]) == {**original, "says": "New description."}


def test_entry_ids_are_allocated_and_do_not_collide_with_explicit_or_reserved_ids():
    """Given kind-only creates, when put allocates ids, order and reservations cannot change identity."""
    batch: list[Value] = [{"address": "pain", "create": {"area": "work", "says": says}} for says in ("Lost work.", "Slow work.")]
    first = preview_batch(Snapshot(), batch)
    assert first.snapshot is not None
    second = preview_batch(Snapshot(), list(reversed(batch)))
    assert second.snapshot is not None
    assert {entry.text("says"): address for address, entry in first.snapshot.entries.items()} == {
        entry.text("says"): address for address, entry in second.snapshot.entries.items()
    }
    reserved = frozenset(entry.text("id") for entry in first.snapshot.entries.values())
    third = preview_batch(Snapshot(reserved_ids=reserved), batch)
    assert third.snapshot is not None
    assert not reserved & {entry.text("id") for entry in third.snapshot.entries.values()}


def test_cli_bootstraps_missing_directory_and_displays_complete_candidate(tmp_path, capsys):
    """Given no directory, when put previews a bootstrap batch, ids and all fields are visible without writes."""
    path = tmp_path / "batch.yml"
    any_yaml.replace(path, bootstrap())
    target = tmp_path / "new-base"
    assert run(["put", str(target), "--preview", "--file", str(path)]) == 0
    output = capsys.readouterr().out
    assert "preview valid; no files saved" in output
    candidate = any_yaml.load_plain(output.split("# candidate\n")[1])
    assert isinstance(candidate, dict)
    rendered = Record(cast("dict[str, Value]", candidate))
    assert rendered.child("entries").child("flow/job").records("steps")[0].text("id")
    assert rendered.child("base") == Record({"format": "ogy-v3", "constitution": "area/constitution"})
    assert not target.exists()


def test_revised_t1_batch_preserves_handling_holes_and_parameter_boundary():
    """Given revised T1, when bootstrapped through put, four policy parameters and fourteen call holes survive."""
    path = Path("evals/T1-capture/revised/batch.yml")
    batch = cast("Value", any_yaml.load_plain(path.read_text(encoding="utf-8")))
    result = preview_batch(Snapshot(), batch)
    assert result.snapshot is not None
    assert len(result.snapshot.entries) == 38
    assert {address for address in result.snapshot.entries if address.startswith("parameter/")} == {
        "parameter/roles",
        "parameter/quota-fallback",
        "parameter/web-start-wait",
        "parameter/follow-up-deadline",
    }
    assert result.snapshot.entries["parameter/follow-up-deadline"].value("value") is Unresolved.UNKNOWN
    assert sum(f.check in {"C5d", "C5f"} for f in result.findings) == 14
    assert not [f for f in result.findings if f.check in {"R1", "R2", "R3", "C1"}]
    frozen = load_fixture(Path("evals/T1-capture/sol/entries"))
    retained = {address for address in result.snapshot.entries if address.startswith("parameter/")}
    for address in retained:
        assert result.snapshot.entries[address] == frozen.entries[address]
    for address, entry in result.snapshot.entries.items():
        assert read_entry(literal_data(record_data(entry)), Path(entry.address + ".yml"), Path()) == entry
        if address.startswith("flow/"):
            before = {step.text("id"): step for step in frozen.entries[address].records("steps")}
            for step in entry.records("steps"):
                assert step.strings("uses") == [target for target in before[step.text("id")].strings("uses") if target in retained]
    assert {(f.identity, f.obligation, f.result) for f in result.findings if f.check in {"C5d", "C5f"}} == {
        (f.identity, f.obligation, f.result) for f in check(frozen) if f.check in {"C5d", "C5f"}
    }


@pytest.mark.parametrize("mutation", ["value", "unit", "consumer", "obligation"])
def test_t1_replay_refuses_changed_meaning_with_unchanged_counts(monkeypatch, mutation, t1_capture):
    """C1: Given unchanged counts, the replay still detects altered policy, consumers or call obligations."""

    def tampered(*args, **kwargs):
        result = preview_batch(*args, **kwargs)
        assert result.snapshot is not None
        if mutation in {"value", "unit"}:
            result.snapshot.entries["parameter/web-start-wait"].write(mutation, 999 if mutation == "value" else "hours")
        elif mutation == "consumer":
            result.snapshot.entries["flow/launch"].records("steps")[0].write("uses", [])
        else:
            return replace(result, findings=tuple(replace(f, result="other") if f.check == "C5d" else f for f in result.findings))
        return result

    monkeypatch.setattr("ogy.write.transactions.preview_batch", tampered)
    script = str(t1_capture / "revised/capture.py")
    monkeypatch.setattr(sys, "argv", [script])
    with pytest.raises(ValueError, match=r"retained parameter|consumer|call obligations"):
        runpy.run_path(script, run_name="__main__")


@pytest.mark.parametrize("explicit", [False, True])
@pytest.mark.parametrize("saving", [False, True])
def test_unbound_direct_fill_is_r1(explicit, saving):
    """ogy-ul5v: The owner's option-only decision applies before and after allocation."""
    step: dict[str, Value] = {"does": {"fill": "job"}, **({"id": "work"} if explicit else {})}
    members: list[Value] = [{"address": "flow/f", "create": {"area": "work", "steps": [step]}}]
    batch: Value = {"members": members, "inspection": {"absent": ["flow/f"]}} if saving else members
    result = preview_batch(Snapshot(), batch)
    assert result.snapshot is None and not result.can_save
    assert any(f.check == "R1" for f in result.findings)


def test_bound_creations_keep_content_identity_and_reference_on_reorder():
    """B1: Given distinct bound meanings, reordering must preserve each id and the reference's meaning."""
    members: list[Value] = [
        {"address": "pain", "create": {"area": "work", "says": {"fill": "msg"}}, "fills": {"msg": message}} for message in ("aaa", "bbb")
    ]
    first = preview_batch(Snapshot(), members)
    assert first.snapshot is not None
    identities = {entry.text("says"): address for address, entry in first.snapshot.entries.items()}
    caller: Value = {"address": "flow/caller", "create": {"area": "work", "because": [identities["aaa"]]}}
    for ordered in (members, list(reversed(members))):
        result = preview_batch(
            Snapshot(),
            {
                "members": [caller, *ordered],
                "inspection": {"absent": ["flow/caller", *identities.values()]},
            },
        )
        assert result.snapshot is not None and result.can_save
        assert {
            entry.text("says"): address for address, entry in result.snapshot.entries.items() if address.startswith("pain/")
        } == identities
        assert result.snapshot.entries[identities["aaa"]].text("says") == "aaa"


def test_order_only_sibling_differences_require_explicit_ids():
    """Round 4: Indistinguishable multiset seeds refuse rather than narrowing the reorder guarantee."""
    steps: list[Value] = [
        {"does": "Go", "outcomes": [{"label": "A"}, {"label": "B"}]},
        {"does": "Go", "outcomes": [{"label": "B"}, {"label": "A"}]},
    ]
    for ordered in (steps, list(reversed(steps))):
        result = preview_batch(Snapshot(), [{"address": "flow/job", "create": {"area": "work", "steps": ordered}}])
        assert result.snapshot is None and result.findings[0].check == "R1"
        assert "explicit ids" in result.findings[0].text


@pytest.mark.parametrize(
    "field,item",
    [
        ("steps", {"does": "Work"}),
        ("options", {"label": "Work"}),
        ("entries", {"kind": "start", "source": "actor/service"}),
        ("outcomes", {"label": "Done"}),
    ],
)
def test_ambiguous_anonymous_local_records_require_explicit_ids(field, item):
    """Given identical anonymous siblings, refuse instead of using traversal order as a tie breaker."""
    kind = "decision" if field == "options" else "flow"
    patch: dict[str, Value] = {"area": "work", field: [deepcopy(item), deepcopy(item)]}
    if field == "outcomes":
        patch = {"area": "work", "steps": [{"id": "work", "outcomes": patch[field]}]}
    result = preview_batch(Snapshot(), [{"address": f"{kind}/job", "create": patch}])
    assert result.snapshot is None
    assert result.findings[0].check == "R1" and "explicit ids" in result.findings[0].text


def test_ambiguous_kind_only_creations_require_explicit_ids():
    """Given two creations with the same final content, refuse instead of allocating suffixes by order."""
    members: list[Value] = [
        {"address": "pain", "create": {"area": "work", "says": {"fill": name}}, "fills": {name: "Same"}} for name in ("first", "second")
    ]
    result = preview_batch(Snapshot(), members)
    assert result.snapshot is None
    assert result.findings[0].check == "R1" and "explicit ids" in result.findings[0].text


def test_anonymous_creation_compares_complete_content_after_null_deletion():
    """Given equivalent final creates, explicit default metadata or null deletion cannot hide ambiguity."""
    result = preview_batch(
        Snapshot(),
        [
            {"address": "pain", "create": {"area": "work"}},
            {"address": "pain", "create": {"kind": "pain", "area": "work", "says": None}},
        ],
    )
    assert result.snapshot is None
    assert result.findings[0].check == "R1" and "explicit ids" in result.findings[0].text


def test_whole_list_fill_refuses_unbound_markers_in_supplied_content():
    """ogy-ul5v: Supplied markers are not rebound and cannot survive outside effects."""
    result = preview_batch(
        Snapshot(),
        [
            {
                "address": "flow/f",
                "create": {"area": "work", "steps": {"fill": "actions"}},
                "fills": {"actions": [{"does": {"fill": "job"}}]},
            }
        ],
    )
    assert result.snapshot is None
    assert any(f.check == "R1" for f in result.findings)


@pytest.mark.parametrize("remove_first", [False, True])
def test_anonymous_replacement_cannot_reuse_a_known_local_id(remove_first):
    """B3: Given an existing or previously omitted step, an anonymous replacement gets a fresh identity."""
    first = preview_batch(Snapshot(), [{"address": "flow/f", "create": {"area": "work", "steps": [{"does": "Work"}]}}])
    assert first.snapshot is not None
    original = first.snapshot.entries["flow/f"].records("steps")[0].text("id")
    baseline = first.snapshot
    if remove_first:
        removed = preview_batch(baseline, [{"address": "flow/f", "patch": {"steps": []}}])
        assert removed.snapshot is not None
        baseline = removed.snapshot
    result = preview_batch(baseline, [{"address": "flow/f", "patch": {"steps": [{"does": "Work"}]}}])
    assert result.snapshot is not None
    assert result.snapshot.entries["flow/f"].records("steps")[0].text("id") != original


def test_available_removed_part_reservations_are_excluded_from_allocation():
    """B3: Given a loaded removal reservation, an anonymous step cannot allocate its reserved id."""
    first = preview_batch(Snapshot(), [{"address": "flow/f", "create": {"area": "work", "steps": [{"does": "Work"}]}}])
    assert first.snapshot is not None
    original = first.snapshot.entries["flow/f"].records("steps")[0].text("id")
    baseline = Snapshot(reserved_parts=frozenset({("flow/f#steps", original)}))
    result = preview_batch(baseline, [{"address": "flow/f", "create": {"area": "work", "steps": [{"does": "Work"}]}}])
    assert result.snapshot is not None
    assert result.snapshot.entries["flow/f"].records("steps")[0].text("id") != original


@pytest.mark.parametrize(
    "field,kind,value",
    [
        ("steps", "flow", [{"does": "Work"}]),
        ("options", "decision", [{"label": "Work"}]),
        ("entries", "flow", [{"kind": "start", "source": "actor/service"}]),
        ("outcomes", "flow", [{"label": "Done"}]),
    ],
)
def test_whole_list_fills_allocate_the_same_ids_as_direct_content(field, kind, value):
    """B4: Given an entire list as a fill, bind it before allocating any local ids."""
    candidates = []
    variants: list[tuple[Value, dict[str, Value]]] = [(value, {}), ({"fill": "items"}, {"items": value})]
    for content, fills in variants:
        patch: dict[str, Value] = {"area": "work", field: content}
        if field == "outcomes":
            patch = {"area": "work", "steps": [{"id": "work", "outcomes": content}]}
        result = preview_batch(Snapshot(), [{"address": f"{kind}/job", "create": patch, "fills": fills}])
        assert result.snapshot is not None
        candidates.append(record_data(result.snapshot.entries[f"{kind}/job"]))
    assert candidates[0] == candidates[1]


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")], ids=["nan", "inf", "negative-inf"])
@pytest.mark.parametrize("nested", [False, True])
def test_nonfinite_allocation_has_the_same_content_as_explicit_identity(value, nested):
    """B5: Given a supported nonfinite literal, anonymity cannot add a fingerprint refusal."""
    patch: dict[str, Value]
    if nested:
        patch = {"area": "work", "options": [{"label": "Set", "sets": {"parameter/p": {"area": "work", "value": value}}}]}
        address = "decision/job"
    else:
        patch = {"area": "work", "value": value}
        address = "parameter"
    result = preview_batch(Snapshot(), [{"address": address, "create": patch}])
    assert result.snapshot is not None
    for entry in result.snapshot.entries.values():
        assert read_entry(literal_data(record_data(entry)), Path(entry.address + ".yml"), Path()) == entry
    explicit = deepcopy(patch)
    if nested:
        options = explicit["options"]
        assert isinstance(options, list) and isinstance(options[0], dict)
        options[0]["id"] = "set"
    control = preview_batch(Snapshot(), [{"address": address if nested else "parameter/p", "create": explicit}])
    assert control.snapshot is not None
    if nested:
        actual = record_data(result.snapshot.entries[address].options()[0])["sets"]
        expected = record_data(control.snapshot.entries[address].options()[0])["sets"]
        assert same_literal(actual, expected)
    else:
        assert same_literal(next(iter(result.snapshot.entries.values())).value("value"), value)


@pytest.mark.parametrize("linked", [False, True])
def test_bootstrap_refuses_a_directory_under_a_regular_file(tmp_path, capsys, linked):
    """B6: Given a file ancestor, bootstrap refuses the impossible target without publishing a candidate."""
    parent = tmp_path / "file.yml"
    parent.write_text("file", encoding="utf-8")
    if linked:
        alias = tmp_path / "linked"
        alias.symlink_to(parent)
        parent = alias
    batch = tmp_path / "batch.yml"
    any_yaml.replace(batch, bootstrap())
    assert run(["put", str(parent / "entries"), "--preview", "--file", str(batch)]) == 3
    assert "# candidate" not in capsys.readouterr().err


def test_sparse_patch_replaces_a_whole_list_including_each_item():
    """Sonnet B: Given id-bearing steps, a list patch replaces whole items rather than merging by id."""
    initial = preview_batch(Snapshot(), bootstrap())
    assert initial.snapshot is not None
    entry = initial.snapshot.entries["flow/job"]
    patch: list[Value] = [{"id": entry.records("steps")[0].text("id"), "does": "Changed action."}]
    result = preview_batch(initial.snapshot, [{"address": "flow/job", "patch": {"steps": patch}}])
    assert result.snapshot is not None
    assert record_data(result.snapshot.entries["flow/job"])["steps"] == patch
    assert not result.snapshot.entries["flow/job"].records("steps")[0].has("who")
    assert not result.snapshot.entries["flow/job"].records("steps")[0].has("outcomes")


@pytest.mark.parametrize("field,kind", [("facts", "term"), ("states", "term"), ("proposal", "decision")])
def test_supplied_complete_field_rejects_sparse_deletions(field, kind):
    """Round 4 A1: Supplied field values use the full schema, even though authored patches permit deletion."""
    initial = preview_batch(
        Snapshot(),
        [
            {
                "address": f"{kind}/t",
                "create": {
                    "area": "work",
                    **({field: {"color": {"says": "Shade"}}} if kind == "term" else {}),
                },
            }
        ],
    )
    assert initial.snapshot is not None
    supplied: Value = {"color": None} if kind == "term" else {"why": None}
    result = preview_batch(initial.snapshot, [{"address": f"{kind}/t", "patch": {field: {"fill": "new"}}, "fills": {"new": supplied}}])
    assert result.snapshot is None and result.findings[0].check == "R1"
    if kind == "term":
        control = preview_batch(initial.snapshot, [{"address": f"{kind}/t", "patch": {field: {"color": None}}}])
        assert control.snapshot is not None
    else:
        control = preview_batch(initial.snapshot, [{"address": f"{kind}/t", "patch": {field: {"fill": "new"}}, "fills": {"new": {}}}])
        assert control.snapshot is not None


def test_fill_binding_is_once_even_when_another_name_is_supplied():
    """Round 4 A2: A supplied marker stays a marker; only the independently authored field consumes b."""
    result = preview_batch(
        Snapshot(),
        [
            {
                "address": "decision/d",
                "create": {
                    "area": "work",
                    "options": [
                        {
                            "id": "specify",
                            "sets": {"parameter/p": {"area": "work", "value": {"fill": "a"}, "unit": {"fill": "b"}}},
                        }
                    ],
                },
                "fills": {"a": {"fill": "b"}, "b": "days"},
            }
        ],
    )
    assert result.snapshot is not None
    option = result.snapshot.entries["decision/d"].options()[0]
    serialized = literal_data(record_data(option))
    assert isinstance(serialized, dict)
    assert serialized["sets"] == {
        "parameter/p": {"area": "work", "value": {"fill": "b"}, "unit": "days"},
    }
    assert any(f.check == "C6a" for f in result.findings)


def inspected_patch(snapshot, address, patch):
    return preview_batch(
        snapshot,
        {
            "members": [{"address": address, "patch": patch}],
            "inspection": {
                "targets": [{"address": address, "seen": fingerprint(record_data(snapshot.entries[address]))}],
            },
        },
    )


@pytest.mark.parametrize(
    "field,kind",
    [
        ("steps", "flow"),
        ("options", "decision"),
        ("entries", "flow"),
        ("outcomes", "flow"),
        ("facts", "term"),
        ("states", "term"),
    ],
)
def test_explicit_removed_local_identity_cannot_be_reintroduced(field, kind):
    """Round 4 B1: A detached snapshot refuses explicit resurrection of every local id/key class."""
    body: dict[str, Value] = {"id": "old"}
    if field == "entries":
        body.update({"kind": "start", "source": "unknown"})
    content: Value = {"old": {"says": "Old"}} if field in {"facts", "states"} else [body]
    deletion: Value = {"old": None} if field in {"facts", "states"} else []
    before: dict[str, Value] = {field: content}
    removed: dict[str, Value] = {field: deletion}
    if field == "outcomes":
        before = {"steps": [{"id": "parent", "outcomes": content}]}
        removed = {"steps": [{"id": "parent", "outcomes": []}]}
    address = f"{kind}/f"
    first = preview_batch(Snapshot(), [{"address": address, "create": {"area": "work", **before}}])
    assert first.snapshot is not None
    second = inspected_patch(first.snapshot, address, removed)
    assert second.snapshot is not None and second.can_save
    result = inspected_patch(second.snapshot, address, before)
    assert result.snapshot is None and any(f.check == "R1" for f in result.findings)


def test_unrelated_owner_and_batch_splitting_do_not_change_local_ids():
    """Round 4 B2: Identical steps in different flows keep their qualified ids and references in any batching."""
    area = preview_batch(Snapshot(), [{"address": "area/work", "create": {"area": "work"}}])
    assert area.snapshot is not None
    creation: Value = {"address": "flow/f", "create": {"area": "work", "steps": [{"does": "Go"}]}}
    alone = preview_batch(area.snapshot, [creation])
    assert alone.snapshot is not None
    identity = alone.snapshot.entries["flow/f"].records("steps")[0].text("id")
    other: Value = {"address": "flow/other", "create": {"area": "work", "steps": [{"does": "Go"}]}}
    sibling = preview_batch(area.snapshot, [other])
    assert sibling.snapshot is not None
    referenced: Value = {
        "address": "flow/f",
        "create": {
            "area": "work",
            "steps": [{"does": "Go"}],
            "entries": [
                {
                    "id": "request",
                    "kind": "start",
                    "source": "unknown",
                    "to": f"flow/f#steps/{identity}",
                }
            ],
        },
    }
    for base, batch in ((sibling.snapshot, [referenced]), (area.snapshot, [creation, other]), (area.snapshot, [other, creation])):
        result = preview_batch(base, batch)
        assert result.snapshot is not None
        assert result.snapshot.entries["flow/f"].records("steps")[0].text("id") == identity
        assert not [f for f in result.findings if f.check == "C1"]


@pytest.mark.parametrize("bad_index", [0, 1])
def test_ambiguous_identity_names_its_actual_member(bad_index):
    """Round 4 B4: Both subject and structured occurrence identify the member whose allocation failed."""
    bad: Value = {"address": "flow/f", "create": {"area": "work", "steps": [{"does": "Go"}, {"does": "Go"}]}}
    good: Value = {"address": "area/work", "create": {"area": "work"}}
    result = preview_batch(Snapshot(), [bad, good] if bad_index == 0 else [good, bad])
    assert result.snapshot is None
    assert result.findings[0].subject == "flow/f"
    assert result.findings[0].occurrence == ("batch", bad_index, "id")


def test_spec_keeps_main_reordering_and_once_binding_contracts():
    """Round 4: Slice 15 must not qualify the main specification's identity or binding promises."""
    spec = Path("docs/thoughts/rethink/design-v3.md").read_text(encoding="utf-8")
    assert "Reordering never changes identity." in spec
    assert "binds named patch-field markers once before" in spec
    assert "A marker left in a field outside option effects is R1." not in spec


def test_reordering_alternatives_cannot_change_their_target_part_ids():
    """Anonymous enclosing options keep explicit effect targets stable when alternatives reorder."""
    options: list[Value] = [
        {"label": label, "sets": {"flow/f": {"area": "work", "steps": [{"id": f"work-{label}", "does": "Go"}]}}} for label in ("A", "B")
    ]
    meanings = []
    for ordered in (options, list(reversed(options))):
        result = preview_batch(Snapshot(), [{"address": "decision/d", "create": {"area": "work", "options": ordered}}])
        assert result.snapshot is not None
        mapping = {}
        for option in result.snapshot.entries["decision/d"].options():
            effects = record_data(option)["sets"]
            assert isinstance(effects, dict) and isinstance(effects["flow/f"], dict)
            mapping[option.text("label")] = Record(effects["flow/f"]).records("steps")[0].text("id")
        meanings.append(mapping)
    assert meanings[0] == meanings[1]


@pytest.mark.parametrize(
    "field,kind",
    [("steps", "flow"), ("outcomes", "flow"), ("options", "decision"), ("entries", "flow"), ("facts", "term"), ("states", "term")],
)
def test_pending_effect_cannot_keep_a_removed_target_identity_alive(field, kind):
    """Round 5 B1: Given an unanswered effect, removing a live part still retires its identity."""
    body: dict[str, Value] = {"id": "old"}
    if field == "entries":
        body.update({"kind": "start", "source": "unknown"})
    content: Value = {"old": {"says": "Old"}} if field in {"facts", "states"} else [body]
    before: dict[str, Value] = {field: content}
    removed: dict[str, Value] = {field: {"old": None} if field in {"facts", "states"} else []}
    if field == "outcomes":
        before = {"steps": [{"id": "parent", "outcomes": content}]}
        removed = {"steps": [{"id": "parent", "outcomes": []}]}
    address = f"{kind}/f"
    first = preview_batch(
        Snapshot(),
        [
            {"address": address, "create": {"area": "work", **before}},
            {
                "address": "decision/d",
                "create": {
                    "area": "work",
                    "options": [
                        {"id": "pending", "sets": {address: before}},
                    ],
                },
            },
        ],
    )
    assert first.snapshot is not None
    second = inspected_patch(first.snapshot, address, removed)
    assert second.snapshot is None and any("decision/d#options/pending" in f.subject and f.check == "R1" for f in second.findings)
    cleared = inspected_patch(first.snapshot, "decision/d", {"options": []})
    assert cleared.snapshot is not None
    second = inspected_patch(cleared.snapshot, address, removed)
    assert second.snapshot is not None and second.can_save
    result = inspected_patch(second.snapshot, address, before)
    assert result.snapshot is None and any(f.check == "R1" for f in result.findings)


@pytest.mark.parametrize("submission", ["together", "reversed", "split", "explicit-option"])
@pytest.mark.parametrize("effect_action", ["Other", "Go"])
def test_explicit_effect_target_reservations_survive_anonymous_options(submission, effect_action):
    """Round 5 B2: All four submission shapes reserve the same explicit target id before allocation."""
    initial = preview_batch(Snapshot(), [{"address": "flow/f", "create": {"area": "work"}}])
    assert initial.snapshot is not None
    base = initial.snapshot
    seed = inspected_patch(base, "flow/f", {"steps": [{"does": "Go"}]})
    assert seed.snapshot is not None
    identity = seed.snapshot.entries["flow/f"].records("steps")[0].text("id")
    option: dict[str, Value] = {"label": "Keep alternative", "sets": {"flow/f": {"steps": [{"id": identity, "does": effect_action}]}}}
    if submission == "explicit-option":
        option["id"] = "keep"
    decision: Value = {"address": "decision/d", "create": {"area": "work", "options": [option]}}
    patch: Value = {"address": "flow/f", "patch": {"steps": [{"does": "Go"}]}}
    members = [decision, patch] if submission == "reversed" else [patch, decision]
    if submission == "split":
        declared = preview_batch(base, {"members": [decision], "inspection": {"absent": ["decision/d"]}})
        assert declared.snapshot is not None and declared.can_save
        base, members = declared.snapshot, [patch]
    result = preview_batch(
        base,
        {
            "members": members,
            "inspection": {
                "absent": [] if submission == "split" else ["decision/d"],
                "targets": [
                    {"address": "flow/f", "seen": fingerprint(record_data(base.entries["flow/f"]))},
                ],
            },
        },
    )
    assert result.snapshot is not None and result.can_save
    assert result.snapshot.entries["flow/f"].records("steps")[0].text("id") == identity + "-1"


def test_hypothetical_part_is_not_retired_when_its_option_disappears():
    """A referenced identity that was never live remains available for its first actual creation."""
    first = preview_batch(
        Snapshot(),
        [
            {"address": "flow/f", "create": {"area": "work"}},
            {
                "address": "decision/d",
                "create": {
                    "area": "work",
                    "options": [
                        {"id": "pending", "sets": {"flow/f": {"steps": [{"id": "future", "does": "Possible"}]}}},
                    ],
                },
            },
        ],
    )
    assert first.snapshot is not None
    second = inspected_patch(first.snapshot, "decision/d", {"options": []})
    assert second.snapshot is not None and second.can_save
    result = inspected_patch(second.snapshot, "flow/f", {"steps": [{"id": "future", "does": "Actual"}]})
    assert result.snapshot is not None and result.can_save


def submit_reservation_pair(base, first, second, submission, absent=()):
    def submit(snapshot, members):
        return preview_batch(
            snapshot,
            {
                "members": members,
                "inspection": {
                    "absent": [*absent, *(m["address"] for m in members if "create" in m and "/" in m["address"])],
                    "targets": [
                        {"address": m["address"], "seen": fingerprint(record_data(snapshot.entries[m["address"]]))}
                        for m in members
                        if "patch" in m
                    ],
                },
            },
        )

    if submission in {"split", "live-first"}:
        if submission == "live-first":
            first, second = second, first
        initial = submit(base, [first])
        assert initial.snapshot is not None and initial.can_save
        return submit(initial.snapshot, [second])
    return submit(base, [second, first] if submission == "reversed" else [first, second])


@pytest.mark.parametrize("submission", ["combined", "reversed", "split"])
@pytest.mark.parametrize("target_kind", ["pain", "parameter"])
@pytest.mark.parametrize("null", [False, True])
def test_effect_entry_addresses_reserve_base_wide_ids(submission, target_kind, null):
    """Round 6 B1: An explicit effect address, including a null, cannot collide with an anonymous create."""
    creation: Value = {"address": "pain", "create": {"area": "work", "says": "Problem"}}
    seed = preview_batch(Snapshot(), [creation])
    assert seed.snapshot is not None
    identity = next(iter(seed.snapshot.entries.values())).text("id")
    decision = {
        "address": "decision/d",
        "create": {
            "area": "work",
            "options": [
                {
                    "label": "Future",
                    "sets": {f"{target_kind}/{identity}": None if null else {"area": "work", "says": "Independent"}},
                }
            ],
        },
    }
    result = submit_reservation_pair(Snapshot(), decision, creation, submission, [f"pain/{identity}", f"pain/{identity}-1"])
    assert result.snapshot is not None and result.can_save
    address = f"pain/{identity}-1"
    assert result.snapshot.entries[address].text("says") == "Problem"
    projected = option_snapshot(result.snapshot, result.snapshot.entries["decision/d"].options()[0])
    assert address in projected.entries
    cleared = inspected_patch(result.snapshot, "decision/d", {"options": []})
    assert cleared.snapshot is not None and cleared.can_save
    available = preview_batch(cleared.snapshot, [creation])
    assert available.snapshot is not None and f"pain/{identity}" in available.snapshot.entries


@pytest.mark.parametrize("field", ["steps", "outcomes", "options", "entries"])
@pytest.mark.parametrize("explicit", [False, True])
@pytest.mark.parametrize("filled", [False, True])
def test_effect_parts_require_explicit_ids_but_the_enclosing_option_can_be_anonymous(field, explicit, filled):
    """Round 7: Shared patch validation refuses anonymous effect parts, including whole-list inputs."""
    item: dict[str, Value] = {"id": "named"} if explicit else {}
    if field == "entries":
        item.update({"kind": "start", "source": "unknown"})
    values: Value = {"fill": "items"} if filled else [item]
    patch: dict[str, Value] = {"area": "work", field: values}
    if field == "outcomes":
        patch = {"area": "work", "steps": [{"id": "parent", "outcomes": values}]}
    target = "decision/target" if field == "options" else "flow/target"
    member: Value = {
        "address": "decision/d",
        "create": {"area": "work", "options": [{"label": "Future", "sets": {target: patch}}]},
        "fills": {"items": [item]} if filled else {},
    }
    result = preview_batch(Snapshot(), [member])
    if not explicit:
        assert result.snapshot is None and any(f.check == "R1" and "id" in f.text for f in result.findings)
        return
    assert result.snapshot is not None
    option = result.snapshot.entries["decision/d"].options()[0]
    assert option.text("id")
    projected = option_snapshot(result.snapshot, option)
    entry = projected.entries[target]
    parts = (
        entry.records("steps")[0].records("outcomes")
        if field == "outcomes"
        else entry.options()
        if field == "options"
        else entry.records(field)
    )
    assert parts[0].text("id") == "named"
