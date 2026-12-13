"""Definition and route hint scenarios (ogy-pl2c)."""

from pathlib import Path
from shutil import copytree

import any_yaml
import pytest

from ogy.v3.cli import check, run
from ogy.v3.links import Finding
from ogy.v3.model import EffectiveAnswer, Record, literal_data
from ogy.v3.records import record_data
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Context, load

SHOP = Path(__file__).parent / "fixtures/v3/pet-shop"


def write(root, entry):
    path = root / f"{entry.address}.yml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(any_yaml.dump(literal_data(record_data(entry))))


@pytest.mark.parametrize(
    "case,code",
    [
        ("term", "C2b"),
        ("fact", "C2b"),
        ("word", "C3a"),
        ("missing", "C5h"),
        ("participant", "C5h"),
        ("access", "C5h"),
    ],
)
def test_shop_hints_do_not_block_check_readiness_or_loading(tmp_path, capsys, case, code):
    """Given a complete shop, each hint survives save/load without blocking either check."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    snapshot = load(tmp_path)
    if case == "term":
        write(tmp_path, Record({"kind": "term", "id": "pet", "area": "shop", "says": "An animal awaiting placement."}))
    elif case == "fact":
        write(
            tmp_path,
            Record(
                {
                    "kind": "term",
                    "id": "person",
                    "area": "shop",
                    "says": "An adopter.",
                    "because": ["pain/abandoned-reservations"],
                    "facts": {"email": {"says": "The adopter\u2019s reminder address."}},
                }
            ),
        )
    else:
        flow = snapshot.entries["flow/launch"]
        if case == "word":
            flow.write("says", "Reserve STOCK.")
        elif case == "participant":
            flow.records("entries")[0].write("source", "actor/visitor")
            write(tmp_path, Record({"kind": "actor", "id": "visitor", "area": "shop", "nature": "human", "says": "Visitor."}))
        elif case == "missing":
            flow.records("entries")[0].drop("via")
        else:
            flow.records("entries")[0].write("when", {"text": ""})
        write(tmp_path, flow)
    snapshot = load(tmp_path)
    assert not snapshot.errors
    hints = [f for f in check(snapshot) if f.check == code]
    assert hints and all(f.hint and f.category == "hint" for f in hints)
    for flags in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *flags]) == 0
        output = capsys.readouterr().out
        assert code in output
        if flags:
            assert "ready\n" in output


@pytest.mark.parametrize(
    "text,avoided,expected",
    [
        ("STOCK", "stock", True),
        ("Stock\u0300s", "stock", False),
        ("restock", "stock", False),
        ("stocks", "stock", False),
        ("Stock", "stock", True),
        ("Stockà", "stock", False),
        ("restocking", "stock", False),
        ("stockroom", "stock", False),
        ("`stock`", "stock", True),
        ('"stock"', "stock", True),
        ("Pet", "stock", False),
        ("CAFE\u0301", "café", True),
        ("Straße", "STRASSE", True),
    ],
)
def test_avoided_words_match_normalized_whole_words(tmp_path, text, avoided, expected):
    """Allowed synonyms and longer words pass; case, Unicode and quoted spans match."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    snapshot = load(tmp_path)
    term = snapshot.entries["term/animal"]
    term.write("avoid", [avoided])
    write(tmp_path, term)
    flow = snapshot.entries["flow/launch"]
    flow.write("says", text)
    write(tmp_path, flow)
    hints = [f for f in check(load(tmp_path)) if f.check == "C3a"]
    assert bool(hints) == expected
    if hints:
        assert hints[0].field_path == "says"
        assert hints[0].occurrence[:3] == ("says", "avoid", "term/animal")
        assert "term/animal" in hints[0].addresses


def test_duplicate_fact_definitions_name_both_owners(tmp_path):
    """Identical fact definitions under distinct owners suggest comparison, never merging."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    write(
        tmp_path,
        Record(
            {
                "kind": "term",
                "id": "person",
                "area": "shop",
                "says": "An adopter.",
                "because": ["pain/abandoned-reservations"],
                "facts": {"email": {"says": "The adopter\u2019s reminder address."}},
            }
        ),
    )
    hints = [f for f in check(load(tmp_path)) if f.check == "C2b"]
    assert len(hints) == 1
    assert {"term/animal#facts/contact", "term/person#facts/email"} <= set(hints[0].addresses)


@pytest.mark.parametrize("change,variant", [("via", "human-route"), ("source", "route-participant"), ("when", "route-access")])
def test_route_hints_cover_missing_route_participant_and_access(tmp_path, change, variant):
    """An incomplete human route or explicit access predicate produces a specific hint."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    flow = load(tmp_path).entries["flow/launch"]
    route = flow.records("entries")[0]
    route.write(change, {"text": ""} if change == "when" else "")
    write(tmp_path, flow)
    assert any(f.variant.value == f"C5h.{variant}" for f in check(load(tmp_path)))


def test_hint_registry_governs_every_variant():
    """Every hint variant is nonblocking without an emit-site severity argument."""
    families = {"C2b", "C3a", "C5h", "C6b", "C7a", "C8a"}
    for rule in Rule:
        finding = Finding(rule, "flow/launch", "Arbitrary text.", snapshot=Context())
        assert finding.hint == (rule.check in families)
        assert rule.blocking != finding.hint


def test_option_projection_runs_definition_hints_and_diffs_parent(tmp_path):
    """An option introducing avoided text gets a hint; unchanged declarations do not."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    write(
        tmp_path,
        Record(
            {
                "kind": "decision",
                "id": "wording",
                "area": "shop",
                "because": ["pain/abandoned-reservations"],
                "options": [
                    {"id": "bad", "sets": {"flow/launch": {"says": "Reserve stock."}}},
                    {"id": "same", "sets": {"term/animal": {"avoid": ["stock"]}}},
                ],
            }
        ),
    )
    hints = [f for f in check(load(tmp_path)) if f.check == "C3a"]
    assert len(hints) == 1
    assert hints[0].subject == "decision/wording#options/bad/flow/launch"


@pytest.mark.parametrize("same", [False, True])
def test_definition_comparison_is_literal_and_unicode_normalized(tmp_path, same):
    """Distinct animal meanings pass; equivalent case and Unicode definitions compete."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    write(tmp_path, Record({"kind": "term", "id": "cafe", "area": "shop", "says": "A café."}))
    text = "A CAFE\u0301." if same else "An animal's species."
    write(tmp_path, Record({"kind": "term", "id": "species", "area": "shop", "says": text}))
    assert bool([f for f in check(load(tmp_path)) if f.check == "C2b"]) == same


def test_typed_unknown_and_reference_fields_are_never_words(tmp_path):
    """The sentinel, addresses, local choices and avoidance declarations are not prose."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    snapshot = load(tmp_path)
    term = snapshot.entries["term/animal"]
    term.write("avoid", ["unknown", "clerk", "short"])
    write(tmp_path, term)
    actor = snapshot.entries["actor/clerk"]
    actor.write("says", "The adoption operator.")
    write(tmp_path, actor)
    flow = snapshot.entries["flow/launch"]
    flow.records("entries")[0].write("to", "unknown")
    write(tmp_path, flow)
    # Literal prose is deliberately different from the typed unresolved destination.
    assert not [f for f in check(load(tmp_path)) if f.check == "C3a"]
    flow.write("says", "unknown")
    write(tmp_path, flow)
    assert [f for f in check(load(tmp_path)) if f.check == "C3a"]


def test_hints_use_effective_decision_content_and_project_candidate_patches(tmp_path):
    """An inactive candidate label is not effective prose; its changed targets are checked."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    write(
        tmp_path,
        Record(
            {
                "kind": "decision",
                "id": "wording",
                "area": "shop",
                "because": ["pain/abandoned-reservations"],
                "options": [{"id": "unused", "label": "stock", "sets": {"flow/launch": {"says": "Reserve stock."}}}],
            }
        ),
    )
    snapshot = load(tmp_path)
    snapshot.answers = (EffectiveAnswer("old", "decision/wording", Record({"id": "effective", "label": "animal"})),)
    hints = [f for f in check(snapshot) if f.check == "C3a"]
    assert len(hints) == 1
    assert hints[0].subject == "decision/wording#options/unused/flow/launch"


def test_complete_shop_has_no_definition_or_route_hints():
    """The canonical animal wording and matching clerk routes need no suggestions."""
    assert not [f for f in check(load(SHOP)) if f.check in {"C2b", "C3a", "C5h"}]


def test_option_replacing_avoided_word_keeps_new_occurrence(tmp_path):
    """Given stock and goods prose, replacing the avoided word introduces a distinct hint."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    flow = load(tmp_path).entries["flow/launch"]
    flow.write("says", "Stock or goods")
    write(tmp_path, flow)
    write(
        tmp_path,
        Record(
            {
                "kind": "decision",
                "id": "wording",
                "area": "shop",
                "because": ["pain/abandoned-reservations"],
                "options": [{"id": "goods", "sets": {"term/animal": {"avoid": ["goods"]}}}],
            }
        ),
    )
    hints = [f for f in check(load(tmp_path)) if f.check == "C3a"]
    assert {(f.subject, f.occurrence) for f in hints} == {
        ("flow/launch", ("says", "avoid", "term/animal", "stock")),
        ("decision/wording#options/goods/flow/launch", ("says", "avoid", "term/animal", "goods")),
    }


@pytest.mark.parametrize("text", ["", "   "])
def test_each_route_checks_access_without_via(tmp_path, text):
    """A valid clerk route cannot hide another route's blank access restriction without via."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    flow = load(tmp_path).entries["flow/launch"]
    route = dict(record_data(flow.records("entries")[0]))
    route.update(id="restricted", when={"text": text})
    route.pop("via")
    flow.write("entries", [*(record_data(entry) for entry in flow.records("entries")), route])
    write(tmp_path, flow)
    hints = [f for f in check(load(tmp_path)) if f.variant == Rule.ROUTE_ACCESS]
    assert len(hints) == 1
    assert hints[0].occurrence == ("entries", "restricted", "when", "text")


@pytest.mark.parametrize("family", ["C2b", "C5h"])
def test_hint_identities_distinguish_definition_owners_and_routes(tmp_path, family):
    """Competing owners and separately restricted routes retain independent identities."""
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    snapshot = load(tmp_path)
    if family == "C2b":
        for name in ("pet", "creature"):
            write(tmp_path, Record({"kind": "term", "id": name, "area": "shop", "says": snapshot.entries["term/animal"].text("says")}))
    else:
        flow = snapshot.entries["flow/launch"]
        route = flow.records("entries")[0]
        route.write("when", {"text": ""})
        flow.write("entries", [*(record_data(entry) for entry in flow.records("entries")), {**record_data(route), "id": "restricted"}])
        write(tmp_path, flow)
    hints = [f for f in check(load(tmp_path)) if f.check == family]
    assert len(hints) == (3 if family == "C2b" else 2)
    assert len(set(hints)) == len(hints)
