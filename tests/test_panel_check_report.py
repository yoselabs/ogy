"""check-report: a non-strong stay with different moves has one place, and new rows are matched by lens, not by report order."""

import copy
import importlib.util
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from types import ModuleType

PANEL = Path(__file__).resolve().parents[1] / "skills" / "panel"
Json = dict[str, Any]  # pyrefly: ignore[explicit-any]


def _checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location("panel_check_report_stay", PANEL / "check_report.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKER = _checker()


def _example() -> tuple[Json, str]:
    return json.loads((PANEL / "example-grilled.json").read_text()), (PANEL / "example-report.md").read_text()


def _waived() -> tuple[Json, str]:
    """The example with F7 not strong (a P4 waiver on it): out of the Strong table, into Agreed without strong."""
    grilled, report = _example()
    next(it for it in grilled["items"] if it["id"] == "F7")["strong"] = False
    kept = "\n".join(ln for ln in report.splitlines() if not ln.startswith("| F7 "))
    return grilled, kept.replace("strong 4 of 4", "strong 3 of 3").replace("Agreed without strong: none.", AGREED)


AGREED = "Agreed without strong: F7 locked stays; intent-engineer neutral, builder-agent-advocate helps; waived by P4."


def test_a_non_strong_stay_with_different_moves_passes_when_the_agreed_line_names_both_moves():
    grilled, report = _waived()
    errors = [e for e in CHECKER.check(grilled, report)["errors"] if "F7" in e]
    assert errors == []


def test_a_non_strong_stay_with_different_moves_cannot_drop_a_move_or_vanish():
    grilled, report = _waived()
    for line in (AGREED.replace("builder-agent-advocate helps", "builder-agent-advocate"), "Agreed without strong: none."):
        errors = CHECKER.check(grilled, report.replace(AGREED, line))["errors"]
        assert any("F7" in e for e in errors), line


def _two_lenses_one_new_id() -> tuple[Json, str]:
    rows = [
        {"item": "new: shared gap", "lens": "intent-engineer", "move": "widens", "grill": {"verdict": "holds"}},
        {"item": "new: shared gap", "lens": "adversary", "move": "ritual", "grill": {"verdict": "falls"}},
    ]
    grilled = {"items": [{"id": "_new", "new": copy.deepcopy(rows)}]}
    return grilled, "Synthesis: splits 0 of 0, strong 0 of 0, moves changed 0, new rows 2 of 2\nNew items:\n"


def _lines(order: tuple[str, str]) -> str:
    own = {
        "a": "new: shared gap (intent-engineer, widens; holds)",
        "b": "new: shared gap (adversary, ritual; falls)",
    }
    return "".join(f"{own[k]}\n" for k in order)


def test_two_lenses_sharing_a_new_id_pass_in_both_report_orders():
    grilled, head = _two_lenses_one_new_id()
    for order in (("a", "b"), ("b", "a")):
        result = CHECKER.check(grilled, head + _lines(order))
        assert result["checked"]["new rows"] == [2, 2], order
        assert not [e for e in result["errors"] if "new row" in e], order


def test_two_lenses_sharing_a_new_id_fail_when_their_verdicts_are_swapped():
    grilled, head = _two_lenses_one_new_id()
    swapped = "new: shared gap (intent-engineer, widens; falls)\nnew: shared gap (adversary, ritual; holds)\n"
    for text in (swapped, "".join(reversed(swapped.splitlines(keepends=True)))):
        assert CHECKER.check(grilled, head + text)["checked"]["new rows"] == [0, 2]


def test_a_stay_line_must_start_with_the_exact_item_and_pair_each_lens_with_its_own_move():
    grilled, report = _waived()
    bad = {
        "swapped moves": AGREED.replace(
            "intent-engineer neutral, builder-agent-advocate helps", "intent-engineer helps, builder-agent-advocate neutral"
        ),
        "a longer move word": AGREED.replace("helps", "helpshift"),
        "a longer item id": AGREED.replace("F7 locked", "F70 locked"),
    }
    for why, line in bad.items():
        errors = CHECKER.check(grilled, report.replace(AGREED, line))["errors"]
        assert any("F7" in e for e in errors), why


def test_two_stays_on_two_lines_under_the_label_pass():
    grilled, report = _waived()
    second = next(it for it in grilled["items"] if it["id"] == "F7")
    clone = copy.deepcopy(second)
    clone["id"] = "F8"
    grilled["items"].append(clone)
    lines = AGREED + "\nF8 other: intent-engineer neutral, builder-agent-advocate helps; waived by P4."
    errors = CHECKER.check(grilled, report.replace(AGREED, lines))["errors"]
    assert not [e for e in errors if "stays with different moves" in e]


def test_two_new_rows_with_the_same_item_lens_and_move_are_refused_not_scored_by_order():
    row = {"item": "new: shared gap", "lens": "adversary", "move": "ritual"}
    grilled = {"items": [{"id": "_new", "new": [{**row, "grill": {"verdict": "holds"}}, {**row, "grill": {"verdict": "falls"}}]}]}
    result = CHECKER.check(grilled, "Synthesis: splits 0 of 0, strong 0 of 0, moves changed 0, new rows 2 of 2\nNew items:\n")
    assert any("same item, lens and move" in e and "new: shared gap" in e for e in result["errors"])
