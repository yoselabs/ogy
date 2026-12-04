"""The built record: stamps, work left, removal work, sourced changes, and the line format (a hash per field, input and proof)."""

lazy from pathlib import Path

import pytest

from ogy import built
from ogy.built import BuiltError, Line, Parts

SRC = "product/library/quantities.yml"
FEE = "product/library/quantity/late-fee"


def line(own: str = "1d8551a51abd", sourced: dict[str, str] | None = None, **given: dict[str, str]) -> Line:
    return Line({"is": own}, given.get("inputs", {}), given.get("proofs", {}), sourced or {}, built.RUN)


def parts(own: str = "1d8551a51abd", **given: object) -> Parts:
    return Parts({"is": own}, given.get("inputs", {}), given.get("proofs", ()), bool(given.get("proved")))  # type: ignore[arg-type]


def test_stamp_writes_one_flow_line_per_address_sorted(tmp_path: Path) -> None:
    built.stamp(tmp_path, SRC, "product/library/quantity/b", line("1234", sourced={"code:x": "ff"}, inputs={"when a": "01"}))
    built.stamp(tmp_path, SRC, FEE, line(proofs={"tests/test_fee.py::test_fee": "ab"}))
    text = (tmp_path / "built" / SRC).read_text()
    b_line, fee_line = text.splitlines()
    own = "{is: 1d8551a51abd}"
    assert fee_line == f"{FEE}: {{own: {own}, inputs: {{}}, proofs: {{tests/test_fee.py::test_fee: ab}}, sourced: {{}}, how: run}}"
    assert b_line == "product/library/quantity/b: {own: {is: '1234'}, inputs: {when a: '01'}, proofs: {}, sourced: {code:x: ff}, how: run}"
    assert built.read(tmp_path, SRC)["product/library/quantity/b"].inputs == {"when a": "01"}


def test_a_line_read_back_is_the_line_written(tmp_path: Path) -> None:
    written = Line({"is": "a1", "says": "b2"}, {"when q": "c3"}, {"t.py::t": "d4"}, {"code:x": "e5"}, built.BASELINE)
    built.stamp(tmp_path, SRC, FEE, written)
    assert built.read(tmp_path, SRC) == {FEE: written}


def test_unstamp_deletes_line_and_empty_file(tmp_path: Path) -> None:
    built.stamp(tmp_path, SRC, FEE, line())
    built.stamp(tmp_path, SRC, "product/library/quantity/b", line("bb"))
    built.unstamp(tmp_path, SRC, FEE)
    assert list(built.read(tmp_path, SRC)) == ["product/library/quantity/b"]
    built.unstamp(tmp_path, SRC, "product/library/quantity/b")
    assert not (tmp_path / "built" / SRC).exists()


def test_work_left_reads_the_built_record() -> None:
    record = {"b": line("2"), "ok": line("4")}
    now = {"b": parts("9"), "new": parts("5"), "ok": parts("4")}
    assert built.work_left(record, now) == {"b": "changed", "new": "unbuilt"}


def test_a_line_and_its_entry_hash_alike_exactly_when_nothing_moved() -> None:
    now = parts(inputs={"when q": "aa"}, proofs=("t.py::a",), proved=True)
    written = Line(now.own, now.inputs, {"t.py::a": "r1"}, {}, built.RUN)
    assert built.moved(written, now) == [] and written.digest(proved=True) == now.digest()
    assert now.digest() != parts(inputs={"when q": "ab"}, proofs=("t.py::a",), proved=True).digest()


def test_moved_names_the_field_the_input_and_the_proofs_that_changed() -> None:
    written = Line({"is": "1", "unit": "2"}, {"when q": "3", "satisfies r": "4"}, {"t.py::a": "5"}, {}, built.RUN)
    now = Parts({"is": "9", "says": "7"}, {"when q": "3", "then s": "8"}, ("t.py::a", "t.py::b"), proved=True)
    assert built.moved(written, now) == ["own.is", "own.says", "own.unit", "input.satisfies r", "input.then s", "proofs"]


def test_a_receipt_that_differs_under_the_same_proof_item_is_no_work_yet() -> None:
    """The receipts of the proofs are kept for the recheck of the next slice; today only the set of proof items counts."""
    written = Line({"is": "1"}, {}, {"t.py::a": "5"}, {}, built.RUN)
    assert built.moved(written, Parts({"is": "1"}, {}, ("t.py::a",), proved=True)) == []


def test_the_proof_items_count_only_for_a_kind_that_hashes_them() -> None:
    written = Line({"is": "1"}, {}, {"t.py::a": "5"}, {}, built.RUN)
    assert built.moved(written, Parts({"is": "1"}, {}, ("t.py::a", "t.py::b"), proved=False)) == []


def test_an_old_line_reads_as_old_and_is_written_back_as_it_was(tmp_path: Path) -> None:
    path = tmp_path / "built" / SRC
    path.parent.mkdir(parents=True)
    path.write_text(f"{FEE}: {{own: '1', covers: [], sourced: {{code:x: ff}}}}\n")
    old = built.read(tmp_path, SRC)[FEE]
    assert old.legacy and old.old == "1" and old.dropped == ("covers",) and old.sourced == {"code:x": "ff"}
    assert built.moved(old, parts()) == ["everything"]
    built.write(tmp_path, SRC, {FEE: old})
    assert path.read_text() == f"{FEE}: {{own: '1', covers: [], sourced: {{code:x: ff}}}}\n"


def test_an_old_line_with_covers_writes_them_back_as_they_were(tmp_path: Path) -> None:
    path = tmp_path / "built" / SRC
    path.parent.mkdir(parents=True)
    text = f"{FEE}: {{own: '1', covers: [a.py, b.py], sourced: {{code:x: ff}}}}\n"
    path.write_text(text)
    old = built.read(tmp_path, SRC)[FEE]
    assert old.kept_covers == ("a.py", "b.py")
    built.write(tmp_path, SRC, {FEE: old})
    assert path.read_text() == text


def test_an_old_deps_key_reads_and_is_found_until_migrated(tmp_path: Path) -> None:
    path = tmp_path / "built" / SRC
    path.parent.mkdir(parents=True)
    path.write_text(f"{FEE}: {{own: {{is: '1'}}, inputs: {{}}, proofs: {{}}, deps: {{d: x}}, sourced: {{}}, how: run}}\n")
    assert built.read(tmp_path, SRC)[FEE].dropped == ("deps",)
    built.write(tmp_path, SRC, {FEE: Line({"is": "1"})})
    assert "deps" not in path.read_text()


def test_removed_entry_is_work_until_line_deleted(tmp_path: Path) -> None:
    built.stamp(tmp_path, SRC, FEE, line())
    record = built.read_all(tmp_path)
    assert built.removal_work(record, ["product/library/quantity/other"]) == [FEE]
    built.unstamp(tmp_path, SRC, FEE)
    assert built.removal_work(built.read_all(tmp_path), ["product/library/quantity/other"]) == []


def test_changed_symbol_is_reported() -> None:
    record = {FEE: line(sourced={"src/fee.py::fee": "aa", "doc:a.md#fee": "bb"})}
    now = {FEE: {"src/fee.py::fee": "zz", "doc:a.md#fee": "bb"}}
    assert built.sourced_changes(record, now) == {FEE: ["src/fee.py::fee"]}


def test_changed_doc_section_is_reported() -> None:
    record = {FEE: line(sourced={"doc:a.md#fee": "bb"})}
    assert built.sourced_changes(record, {FEE: {"doc:a.md#fee": "cc"}}) == {FEE: ["doc:a.md#fee"]}
    assert built.sourced_changes(record, {FEE: {"doc:a.md#fee": "bb"}}) == {}


GOOD = "own: {is: x}, inputs: {}, proofs: {}, sourced: {}"


@pytest.mark.parametrize(
    "text",
    [
        "a: {own: x}\n",
        "a: {own: 1, covers: [], sourced: {}}\n",  # an old line whose hash is a number
        f"a: {{{GOOD}}}\n",  # no `how`
        f"a: {{{GOOD}, how: sealed}}\n",
        f"a: {{{GOOD}, how: run, covers: []}}\n",
        "a: {own: {is: 1}, inputs: {}, proofs: {}, sourced: {}, how: run}\n",  # a number is no hash
        f"a: {{{GOOD}, how: run}}\na: {{{GOOD}, how: run}}\n",
        "- a\n",
    ],
)
def test_bad_built_line(tmp_path: Path, text: str) -> None:
    path = tmp_path / "built" / SRC
    path.parent.mkdir(parents=True)
    path.write_text(text)
    with pytest.raises(BuiltError):
        built.read(tmp_path, SRC)


def test_address_in_two_files_is_an_error(tmp_path: Path) -> None:
    built.stamp(tmp_path, SRC, FEE, line())
    built.stamp(tmp_path, "library/other.yml", FEE, line())
    with pytest.raises(BuiltError):
        built.read_all(tmp_path)
