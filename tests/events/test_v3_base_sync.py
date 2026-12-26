"""Merged entries and imported chain roots retain independent session content (ogy-lmh64)."""

from shutil import copytree

import any_yaml
import pytest
from tests.review.test_v3_history_review import account, seed
from tests.v3_records import choose
from tests.write.test_v3_answer_creation import save
from tests.write.test_v3_switches_chain import patch
from tests.write.test_v3_switches_oracle import TARGET, seeded
from tests.write.test_v3_writer import contents

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.events.bases import event_bases
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline


def test_merged_independent_fact_and_switched_answers_both_stand(tmp_path):
    root = tmp_path / "entries"
    session = tmp_path / "session-a" / "entries"
    seeded(root, {"says": "old"}, {"apply": {"says": "agreed"}})
    copytree(root, session)
    assert choose(session, "apply").can_save
    assert choose(session, "omit").can_save
    patch(root, TARGET, {"facts": {"age": {"says": "Age in years."}}})
    assert len(load(root).history.events) == 1
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    assert not load(root).errors
    assert not load(root).forks  # one side changed `facts`, the other `says`: the live entry holds both
    patch(root, TARGET, {"avoid": ["beast"]})
    joined = load(root)
    assert not joined.errors
    assert not joined.forks
    assert joined.entries[TARGET].child("facts").child("age").text("says") == "Age in years."


@pytest.mark.parametrize("existing", [False, True])
def test_imported_creation_checks_locked_before_image_even_when_projection_is_unchanged(tmp_path, existing):
    root = tmp_path / "entries"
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
