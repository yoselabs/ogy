"""Merged entries and imported chain roots retain independent session content (ogy-lmh64)."""

from shutil import copytree

import any_yaml
import pytest
from tests.test_v3_answer_creation import save
from tests.test_v3_history_review import account, seed
from tests.test_v3_switches import choose
from tests.test_v3_switches_chain import patch
from tests.test_v3_switches_oracle import TARGET, seeded
from tests.test_v3_writer import contents
from tests.v3_records import LAYOUTS

from ogy.v3.bases import event_bases
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import Value, record_data
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline


@LAYOUTS
def test_merged_independent_fact_refuses_switch_without_writing(tmp_path, layout):
    root = tmp_path / layout
    session = tmp_path / "session-a" / layout
    seeded(root, {"says": "old"}, {"apply": {"says": "agreed"}})
    copytree(root, session)
    assert choose(session, "apply").can_save
    assert choose(session, "omit").can_save
    patch(root, TARGET, {"facts": {"age": {"says": "Age in years."}}})
    assert not load(root).history.events
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    before = contents(root)
    result = choose(root, "apply")
    assert not result.can_save, result.findings
    assert any(
        TARGET in f.text and "content changed outside the chain" in f.text and "nothing was changed" in f.text for f in result.findings
    )
    assert load(root).entries[TARGET].child("facts").child("age").text("says") == "Age in years."
    assert contents(root) == before


@LAYOUTS
@pytest.mark.parametrize("existing", [False, True])
def test_imported_creation_checks_locked_before_image_even_when_projection_is_unchanged(tmp_path, layout, existing):
    root = tmp_path / layout
    entry: dict[str, Value] = {"area": "work", "says": "agreed"}
    seed(root, options=[{"id": "apply", "sets": {TARGET: entry}}])
    baseline = read_baseline(root)
    event = account(baseline.snapshot, chose="apply", include_duration=False)
    decision_ref = fingerprint(record_data(baseline.snapshot.entries["decision/policy"]))
    event["before"] = {"decision/policy": decision_ref, TARGET: None}
    after: dict[str, Value] = {"kind": "term", "id": "animal", **entry}
    ref = fingerprint(after)
    event["after"] = {"decision/policy": decision_ref, TARGET: ref}
    event = event_bases(baseline.snapshot, event, initializes=frozenset({TARGET}))
    batch = {"members": [{"address": TARGET, "create": entry}], "inspection": {"absent": [TARGET]}}
    if existing:
        independent = {**entry, "avoid": ["mine"]}
        # The independently created entry has no answer history from the importing session.
        any_yaml.replace(root / "term/animal.yml", {"kind": "term", "id": "animal", **independent})
        baseline = read_baseline(root)
        batch = {"members": [], "inspection": {}}
    before = contents(root)
    result = save(root, baseline, batch, events={"imported": event}, content={ref: after})
    assert result.can_save is not existing, result.findings
    if existing:
        assert any(TARGET in f.text and "recorded transition" in f.text for f in result.findings), result.findings
        assert load(root).entries[TARGET].value("avoid") == ["mine"]
        assert contents(root) == before
    else:
        assert load(root).entries[TARGET].text("says") == "agreed"
