"""An effective answer's recorded after-state is the before-state patched by what its option sets, and nothing else."""

from typing import cast

import pytest
from tests.review.test_v3_history_review import account, seed
from tests.write.test_v3_writer import contents

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.events.history_events import seal_answer
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch

NOTHING: dict[str, Value] = {"members": [], "inspection": {}}


def forged(snapshot, changes: dict[str, dict[str, Value]]):
    """An answer to the five-day option; each target in `changes` is recorded with those fields added on top of what it should hold."""
    event = account(snapshot, chose="five")
    before: dict[str, Value] = dict(cast("dict[str, Value]", event["before"]))
    after: dict[str, Value] = dict(cast("dict[str, Value]", event["after"]))
    content: dict[str, Value] = {}
    for target, extra in changes.items():
        original = record_data(snapshot.entries[target])
        before[target] = fingerprint(original)
        changed = {**original, **({"value": 5} if target == "parameter/duration" else {}), **extra}
        after[target] = fingerprint(changed)
        content[after[target]] = changed
    body = {key: value for key, value in event.items() if key != "binding"}
    return seal_answer("forged", {**body, "before": before, "after": after}), content


@pytest.mark.parametrize(
    "changes",
    [
        {"parameter/duration": {"says": "Smuggled in."}},
        {"parameter/duration": {}, "pain/need": {"says": "Rewritten by an answer."}},
    ],
    ids=["field-the-option-never-set", "target-the-option-never-named"],
)
def test_an_answer_that_changes_more_than_its_option_sets_is_refused(tmp_path, changes):
    root = tmp_path / "entries"
    seed(root)
    baseline = read_baseline(root)
    event, content = forged(baseline.snapshot, changes)
    before = contents(root)
    result = save_batch(root, baseline, NOTHING, events={"forged": event}, content=content)
    assert not result.can_save
    assert any("answer changes more than its option sets" in finding.text for finding in result.findings), result.findings
    assert contents(root) == before


def test_an_answer_that_changes_only_what_its_option_sets_is_kept(tmp_path):
    root = tmp_path / "entries"
    seed(root)
    baseline = read_baseline(root)
    event, content = forged(baseline.snapshot, {"parameter/duration": {}})
    result = save_batch(root, baseline, NOTHING, events={"forged": event}, content=content)
    assert result.can_save, result.findings
    assert not load(root).errors
