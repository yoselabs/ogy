"""Regressions for the stage-7 panel script findings (skills/panel/merge_panel.py and route_items.py).

The scripts are loaded in process and driven through their main() with sys.argv patched.
"""

import importlib.util
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from types import ModuleType

PANEL = Path(__file__).resolve().parents[2] / "skills" / "panel"
ARCH = "minimalist-architect"
LANG = "language-designer"


NNBSP = chr(0x202F)  # a narrow no-break space, as in `4 000`
Json = dict[str, Any]  # pyrefly: ignore[explicit-any]


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"panel_{name}", PANEL / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SCRIPTS = {"merge_panel.py": _load("merge_panel"), "route_items.py": _load("route_items")}


@dataclass
class Result:
    returncode: int
    stdout: str
    stderr: str


class TestPanelScripts:
    @pytest.fixture(autouse=True)
    def _scratch(self, tmp_path, monkeypatch, capsys):
        self.root = tmp_path
        self.serial = 0
        self.monkeypatch = monkeypatch
        self.capsys = capsys
        monkeypatch.setenv("PANEL_ROUTING_LOG", str(tmp_path / "routing-log.jsonl"))

    def write(self, name, value):
        path = self.root / name
        path.write_text(value if isinstance(value, str) else json.dumps(value))
        return path

    def cli(self, script, *args, ok=True):
        self.monkeypatch.setattr("sys.argv", [script, *map(str, args)])
        self.capsys.readouterr()
        code = 0
        try:
            SCRIPTS[script].main()
        except SystemExit as exit_:
            code = exit_.code
        captured = self.capsys.readouterr()
        stderr = captured.err
        if isinstance(code, str):  # sys.exit("message") prints the message to stderr and exits 1
            stderr += code
            code = 1
        result = Result(code or 0, captured.out, stderr)
        if ok:
            assert result.returncode == 0, result.stdout + result.stderr
        else:
            assert result.returncode != 0, result.stdout + result.stderr
        return result

    def routing(self, scopes=None, registry=None):
        scopes = scopes or {"X": [ARCH, LANG]}
        data: dict[str, object] = {
            "items": [
                {"id": key, "type": "field", "roles": [{"role": role, "why": "type field"} for role in names]}
                for key, names in scopes.items()
            ]
        }
        if registry:
            data["registry"] = str(registry)
        return self.write("routing.json", data)

    def row(self, item="X", **changes):
        row = {
            "rank": "new" if item.startswith("new:") else "1",
            "item": item,
            "finding": "The guard rejects invalid input, preserving the record.",
            "move": "keep",
            "evidence": 'schema.py:12: "reject invalid input"',
            "risk": "Removing the guard could corrupt the record.",
            "impact": "high",
            "confidence": "high",
        }
        row.update(changes)
        return row

    def lens(self, role=ARCH, rows=None, n=None, m=None):
        rows = rows if rows is not None else [self.row()]
        count = sum(not r["item"].startswith("new:") for r in rows)
        cols = ("rank", "item", "finding", "move", "evidence", "risk", "impact", "confidence")
        text = (
            f"Lens: {role}\nInventory: fixture v1\n"
            f"Coverage: examined {count if n is None else n} of {count if m is None else m} items; not examined: none\n"
            "| " + " | ".join(cols) + " |\n|" + "---|" * 8 + "\n"
        )
        text += "".join("| " + " | ".join(r[c] for c in cols) + " |\n" for r in rows)
        self.serial += 1
        return self.write(f"lens-{self.serial}.md", text)

    def validate(self, routing, lens, *args, ok=True):
        return json.loads(self.cli("merge_panel.py", "validate", routing, lens, *args, ok=ok).stdout)

    def merge(self, routing, *lenses):
        return json.loads(self.cli("merge_panel.py", "merge", routing, *lenses).stdout)

    def grill(self, merged, answers=None):
        if answers is None:
            answers = {it["id"]: {r["lens"]: self.attack() for r in it["rows"]} for it in merged["items"]}
        return json.loads(self.cli("merge_panel.py", "grill", self.write("merged.json", merged), self.write("grill.json", answers)).stdout)

    @staticmethod
    def attack(verdict="holds"):
        return {
            "verdict": verdict,
            "why": "Tried malformed input; the guard rejected it.",
            "evidence": "schema.py:12 and a malformed-input replay",
            "confidence": "high",
        }

    def test_01_invalid_files_and_incomplete_lens_unions_are_excluded(self):
        routing = self.routing()
        bad = self.lens(rows=[self.row(impact="banana")])
        merged = self.merge(routing, bad, self.lens(LANG))
        item = merged["items"][0]
        assert [r["lens"] for r in item["rows"]] == [LANG]
        assert item["missing_lenses"] == [ARCH]
        problems = json.dumps(merged["problems"])
        assert "banana" in problems
        assert "no row" in problems
        assert "X" in problems
        assert not self.grill(merged)["items"][0]["strong"]

        routing = self.routing({"X": [ARCH, LANG], "Y": [ARCH]})
        merged = self.merge(routing, self.lens(), self.lens(LANG))
        assert [r["lens"] for r in merged["items"][0]["rows"]] == [LANG]
        assert "Y" in json.dumps(merged["problems"])
        assert merged["items"][1]["missing_lenses"] == [ARCH]

        # A completely absent third lens must be reported and block strong.
        routing = self.routing({"X": [ARCH, LANG, "product-designer"]})
        merged = self.merge(routing, self.lens(), self.lens(LANG))
        assert "product-designer" in json.dumps(merged["problems"])
        assert not self.grill(merged)["items"][0]["strong"]

    def test_02_duplicate_rows_cannot_be_agreement(self):
        routing = self.routing({"X": [ARCH]})
        duplicate = self.lens(rows=[self.row(), self.row()])
        assert "more than one row" in str(self.validate(routing, duplicate, ok=False))
        for lenses in ((duplicate,), (self.lens(), self.lens())):
            merged = self.merge(routing, *lenses)
            assert merged["items"][0]["rows"] == []
            assert "more than one row" in json.dumps(merged["problems"])
            assert not self.grill(merged)["items"][0]["strong"]

    @pytest.mark.parametrize(
        ("cell", "value"), [("move", "garbage"), ("impact", "banana"), ("confidence", "banana"), ("evidence", ""), ("rank", "2")]
    )
    def test_03_new_rows_with_a_bad_cell_are_refused(self, cell, value):
        routing = self.routing({"X": [ARCH]})
        lens = self.lens(rows=[self.row(), self.row("new: guard", **{cell: value})])
        assert cell in str(self.validate(routing, lens, ok=False))

    def test_03_new_rows_are_validated_and_grilled(self):
        routing = self.routing({"X": [ARCH]})
        misplaced = self.lens(rows=[self.row("new: guard"), self.row()])
        assert "precede" in str(self.validate(routing, misplaced, ok=False))
        duplicate = self.lens(rows=[self.row(), self.row("new: guard"), self.row("new: guard")])
        assert "more than one row" in str(self.validate(routing, duplicate, ok=False))
        lens = self.lens(rows=[self.row(), self.row("new: guard")])
        assert self.validate(routing, lens)["errors"] == []
        merged = self.merge(routing, lens)
        grilled = self.grill(merged)
        assert f"new: guard/{ARCH}" in grilled["ungrilled"]
        new = next(i for i in grilled["items"] if i["id"] == "_new")
        assert not new.get("strong", False)
        for verdict in ("holds", "weakened", "falls"):
            grilled = self.grill(merged, {"X": {ARCH: self.attack()}, "new: guard": {ARCH: self.attack(verdict)}})
            assert grilled["ungrilled"] == []
            new = next(i for i in grilled["items"] if i["id"] == "_new")
            assert new["new"][0]["grill"]["verdict"] == verdict
            assert new["new"][0].get("fallen", False) == (verdict == "falls")
            rendered = self.cli("merge_panel.py", "render", self.write("grilled.json", grilled)).stdout
            assert f"; {verdict}" in rendered

    @pytest.mark.parametrize(("n", "m"), [(0, 1), (1, 999), (1, 2)])
    def test_04_both_coverage_counts_match_batch_scope(self, n, m):
        routing = self.routing({"X": [ARCH], "Y": [ARCH]})
        assert "Coverage" in str(self.validate(routing, self.lens(n=n, m=m), "--ids", "X", ok=False))

    def test_04_whole_and_batch_coverage(self):
        routing = self.routing({"X": [ARCH], "Y": [ARCH]})
        assert "Coverage" in str(self.validate(routing, self.lens(m=1), ok=False))
        assert self.validate(routing, self.lens(), "--ids", "X")["errors"] == []

    @pytest.mark.parametrize("risk", ["low", "high"])
    def test_05_item_risk_can_only_raise_run_risk(self, risk):
        inventory = self.write("inventory.jsonl", "\n".join(json.dumps({"id": r, "type": "field", "risk": r}) for r in ("low", "high")))
        routed = json.loads(self.cli("route_items.py", "route", inventory, "--risk", risk).stdout)
        for item in routed["items"]:
            expected = "high" if "high" in (risk, item["id"]) else "low"
            assert item["risk"] == expected
            names = {r["role"] for r in item["roles"]}
            assert ("adversary" in names) == (expected == "high")
            assert ("experimental-scientist" in names) == (expected == "high")

    @pytest.mark.parametrize("verdict", ["weakened", "holds"])
    def test_06_weakened_does_not_certify_strong(self, verdict):
        merged = self.merge(self.routing(), self.lens(), self.lens(LANG))
        grilled = self.grill(merged, {"X": {ARCH: self.attack(), LANG: self.attack(verdict)}})
        assert grilled["items"][0]["strong"] == (verdict == "holds")

    def test_07_rows_must_be_in_lens_and_batch_scope(self):
        routing = self.routing({"X": [ARCH], "Y": [LANG], "Z": [ARCH]})
        output = self.validate(routing, self.lens(rows=[self.row(), self.row("Y"), self.row("Z")]), ok=False)
        assert "outside" in str(output)
        output = self.validate(routing, self.lens(rows=[self.row(), self.row("Z")]), "--ids", "X", ok=False)
        assert "outside" in str(output)

    @pytest.mark.parametrize("cell", ["finding", "evidence"])
    @pytest.mark.parametrize("value", ["", "-", "TBD", "<quote with location>", "..."])
    def test_08_required_cells_reject_empty_and_placeholder_values(self, cell, value):
        routing = self.routing({"X": [ARCH]})
        assert cell in str(self.validate(routing, self.lens(rows=[self.row(**{cell: value})]), ok=False))

    @pytest.mark.parametrize("suffix", ["jsonl", "md"])
    @pytest.mark.parametrize("defect", ["duplicate", "missing type"])
    def test_09_intake_rejects_invalid_inventories(self, suffix, defect):
        rows = [{"id": "X", "type": "field"}, {"id": "X", "type": "check"}] if defect == "duplicate" else [{"id": "X", "type": " "}]
        text = (
            "\n".join(map(json.dumps, rows))
            if suffix == "jsonl"
            else ("| id | type |\n|---|---|\n" + "".join(f"| {r['id']} | {r['type']} |\n" for r in rows))
        )
        result = self.cli("route_items.py", "route", self.write(f"inventory.{suffix}", text), ok=False)
        assert defect in result.stderr

    def test_09_intake_and_classifier_reject_invalid_inputs(self):
        self.write("inventory.jsonl", "")
        self.write("inventory.md", "")
        result = self.cli("route_items.py", "route", self.root, ok=False)
        assert "directory" in result.stderr
        assert "inventory.jsonl" in result.stderr
        assert "inventory.md" in result.stderr
        inventory = self.write("unmatched.jsonl", json.dumps({"id": "X", "type": "unknown type"}))
        routing = self.write("routing.json", self.cli("route_items.py", "route", inventory).stdout)
        before = routing.read_text()
        classifier = self.write("classifier.json", {"X": {"roles": [], "why": "No matching role"}})
        result = self.cli("route_items.py", "log", routing, classifier, ok=False)
        assert "nonempty" in result.stderr
        assert routing.read_text() == before
        assert not (self.root / "routing-log.jsonl").exists()

    def test_log_reports_the_routing_log_path_as_the_caller_spelled_it(self):
        inventory = self.write("unmatched.jsonl", json.dumps({"id": "X", "type": "unknown type"}))
        routing = self.write("routing.json", self.cli("route_items.py", "route", inventory).stdout)
        classifier = self.write("classifier.json", {"X": {"roles": [ARCH], "why": "a field"}})
        self.monkeypatch.chdir(self.root)
        self.monkeypatch.setenv("PANEL_ROUTING_LOG", "./spelled.jsonl")
        result = self.cli("route_items.py", "log", routing, classifier)
        assert "logged to ./spelled.jsonl" in result.stdout

    def test_10_custom_registry_survives_the_pipeline(self):
        reg = json.loads((PANEL / "roles.json").read_text())
        reg["settings"]["batch_size"] = 1
        reg["roles"].append({"name": "custom", "prompt": "Review the field.", "types": ["field"], "moves": {"retain": "stay"}})
        registry = self.write("custom-roles.json", reg)
        inventory = self.write("inventory.jsonl", "\n".join(json.dumps({"id": i, "type": "field"}) for i in ("X", "Y")))
        routing = self.write(
            "routing.json", self.cli("route_items.py", "route", inventory, "--roles", registry, "--only", f"{ARCH},custom").stdout
        )
        assert json.loads(self.cli("route_items.py", "batches", routing, "custom").stdout) == [["X"], ["Y"]]
        lenses = []
        for item in ("X", "Y"):
            for role, move in ((ARCH, "keep"), ("custom", "retain")):
                lens = self.lens(role, [self.row(item, move=move)])
                assert self.validate(routing, lens, "--ids", item)["errors"] == []
                lenses.append(lens)
        merged = self.merge(routing, *lenses)
        assert merged["problems"] == []
        grilled = self.grill(merged)
        assert all(i["strong"] for i in grilled["items"])
        rendered = self.cli("merge_panel.py", "render", self.write("grilled.json", grilled)).stdout
        assert "custom" in rendered
        assert "retain" in rendered
        assert "(strong)" in rendered

    def test_11_intent_engineer_receives_mechanisms_and_aliases(self):
        reg = json.loads((PANEL / "roles.json").read_text())
        types = {"check", "field", "default", "command", "eval"}
        types.update(alias for alias, target in reg["aliases"].items() if target in types)
        inventory = self.write("inventory.jsonl", "\n".join(json.dumps({"id": str(n), "type": t}) for n, t in enumerate(sorted(types))))
        routed = json.loads(self.cli("route_items.py", "route", inventory, "--risk", "medium").stdout)
        for item in routed["items"]:
            assert "intent-engineer" in {r["role"] for r in item["roles"]}, item["type"]

    @pytest.mark.parametrize("routed_roles", [[ARCH], [LANG]])
    def test_12_explicit_ids_define_scope_independently_of_routing(self, routed_roles):
        routing = self.routing({"X": routed_roles, "Y": [LANG]})
        lens = self.lens(rows=[self.row(), self.row("Y")])
        assert self.validate(routing, lens, "--ids", "X,Y")["errors"] == []
        outside = self.validate(routing, lens, "--ids", "X", ok=False)
        assert "item `Y` is outside" in str(outside)
        missing = self.validate(routing, self.lens(), "--ids", "X,Y", ok=False)
        assert "no row for ['Y']" in str(missing)
        unknown = self.validate(routing, self.lens(rows=[self.row("UNKNOWN")]), "--ids", "UNKNOWN", ok=False)
        assert "not an inventory id" in str(unknown)

    def check_registry(self, mutate, *, ok):
        reg = json.loads((PANEL / "roles.json").read_text())
        mutate(reg["roles"])
        registry = self.write("check-roles.json", reg)
        return json.loads(self.cli("route_items.py", "check", "--roles", registry, ok=ok).stdout)

    def test_check_reports_an_external_skill_as_external_not_missing(self):
        out = self.check_registry(lambda roles: None, ok=True)
        assert out["errors"] == []
        assert out["external"] == ["ontology-engineer: iorlas-wip:ontology-designer"]

    def test_check_refuses_a_malformed_external_name(self):
        def bad(roles):
            next(r for r in roles if r.get("external"))["skill"] = "ontology-designer"

        out = self.check_registry(bad, ok=False)
        assert any("not a plugin-qualified name" in e for e in out["errors"])

    def test_check_still_fails_on_a_missing_local_skill(self):
        def gone(roles):
            roles[0]["skill"] = "no-such-skill"

        out = self.check_registry(gone, ok=False)
        assert any("no-such-skill has no SKILL.md" in e for e in out["errors"])

    def test_an_external_role_accepts_its_unqualified_skill_name_as_lens(self):
        routing = self.routing({"X": ["ontology-engineer"]})
        out = self.validate(routing, self.lens(role="ontology-designer"))
        assert out["lens"] == "ontology-engineer"
        assert out["errors"] == []

    def test_a_prompt_only_role_is_not_a_lens_alias(self):
        reg = json.loads((PANEL / "roles.json").read_text())
        # exactly one prompt-only role: with several, an ambiguous match would hide the bug
        reg["roles"] = [r for r in reg["roles"] if r.get("skill")] + [
            {"name": "requirements-engineer", "prompt": "Review.", "types": ["field"], "moves": {"keep": "stay"}}
        ]
        registry = self.write("prompt-only-roles.json", reg)
        routing = self.routing({"X": ["requirements-engineer"]}, registry=registry)
        out = self.validate(routing, self.lens(role="None"), ok=False)
        assert any("not a role" in e for e in out["errors"])

    def test_check_does_not_treat_the_string_false_as_external(self):
        def textual(roles):
            next(r for r in roles if r.get("external"))["external"] = "false"

        out = self.check_registry(textual, ok=False)
        assert out["external"] == []
        assert any("iorlas-wip:ontology-designer has no SKILL.md" in e for e in out["errors"])

    def test_well_formed_output_validates_cleanly(self):
        routing = self.routing({"X": [ARCH], "Y": [ARCH]})
        output = self.validate(routing, self.lens(rows=[self.row(), self.row("Y")]))
        assert output == {"lens": ARCH, "rows": 2, "errors": []}

    def test_normal_merge_grill_and_render(self):
        merged = self.merge(self.routing(), self.lens(), self.lens(LANG))
        assert merged["problems"] == []
        assert merged["items"][0]["agreement"] == "agree-stay"
        assert merged["items"][0]["missing_lenses"] == []
        assert not self.grill(merged, {})["items"][0]["strong"]
        grilled = self.grill(merged)
        assert grilled["ungrilled"] == []
        assert grilled["items"][0]["strong"]
        rendered = self.cli("merge_panel.py", "render", self.write("grilled.json", grilled)).stdout
        assert "agree-stay (strong)" in rendered
        assert ARCH in rendered
        assert LANG in rendered


GRILLED = {
    "items": [
        {"id": "S1", "agreement": "split", "rows": [{"lens": "a", "move": "keep"}, {"lens": "b", "move": "remove"}]},
        {"id": "G1", "agreement": "agree-change", "strong": True, "rows": [{"lens": "a", "move": "merge"}, {"lens": "b", "move": "merge"}]},
        {"id": "_new", "new": [{"item": "new: extra", "lens": "a", "move": "add", "grill": {"verdict": "holds"}}]},
    ]
}
REPORT = """Plain: strong 1, splits 1, single 0, open 0, fallen 0.
Grilling: 1 held, 0 weakened, 0 fell, 4 ungrilled (including 1 new rows).
Synthesis: Fable; checked against grilled.json: splits 1 of 1, strong 1 of 1, moves changed 0, new rows 1 of 1
Strong:
| item | move | lenses | strongest evidence |
|---|---|---|---|
| G1 | merge | a, b | x:1 |
Decisions (splits):
| item | the question | position A | position B | recommendation |
|---|---|---|---|---|
| S1 | keep or remove? | a keep | b remove | keep |
New items: new: extra (a, add; holds)
Pressure: none
"""


class TestCheckReport:
    def run(self, tmp_path, monkeypatch, capsys, report, grilled=None):
        (tmp_path / "grilled.json").write_text(json.dumps(grilled or GRILLED))
        (tmp_path / "report.md").write_text(report)
        monkeypatch.setattr("sys.argv", ["merge_panel.py", "check-report", str(tmp_path / "grilled.json"), str(tmp_path / "report.md")])
        with pytest.raises(SystemExit) as stop:
            SCRIPTS["merge_panel.py"].main()
        return stop.value.code, json.loads(capsys.readouterr().out)

    def test_a_faithful_report_passes(self, tmp_path, monkeypatch, capsys):
        code, out = self.run(tmp_path, monkeypatch, capsys, REPORT)
        assert (code, out["errors"]) == (0, [])

    @pytest.mark.parametrize("count", ["splits 1 of 1, ", "strong 1 of 1, ", "moves changed 0, ", "new rows 1 of 1"])
    def test_a_skipped_check_fails(self, tmp_path, monkeypatch, capsys, count):
        code, out = self.run(tmp_path, monkeypatch, capsys, REPORT.replace(count, ""))
        assert code == 1
        assert any("skipped" in e for e in out["errors"])

    def test_a_split_missing_from_decisions_fails(self, tmp_path, monkeypatch, capsys):
        report = REPORT.replace("| S1 |", "| S9 |")
        code, out = self.run(tmp_path, monkeypatch, capsys, report)
        assert code == 1
        assert "split S1 is not in Decisions" in out["errors"]

    def test_a_changed_move_in_strong_fails(self, tmp_path, monkeypatch, capsys):
        code, out = self.run(tmp_path, monkeypatch, capsys, REPORT.replace("| G1 | merge |", "| G1 | remove |"))
        assert code == 1
        assert any("a move was changed" in e for e in out["errors"])

    def test_a_claimed_count_that_grilled_json_contradicts_fails(self, tmp_path, monkeypatch, capsys):
        code, out = self.run(tmp_path, monkeypatch, capsys, REPORT.replace("strong 1 of 1", "strong 2 of 2"))
        assert code == 1
        assert any("grilled.json gives 1 of 1" in e for e in out["errors"])

    def test_a_new_row_without_its_verdict_fails(self, tmp_path, monkeypatch, capsys):
        report = REPORT.replace("(a, add; holds)", "(a, add)")
        code, out = self.run(tmp_path, monkeypatch, capsys, report)
        assert code == 1
        assert any("new rows 1 of 1; grilled.json gives 0 of 1" in e for e in out["errors"])

    @pytest.mark.parametrize(
        ("old", "new"),
        [
            ("; holds", ""),
            ("new rows 1 of 1", "new rows 0 of 1"),
            ("| G1 | merge | a, b | x:1 |", "| G1 |"),
            ("| S1 | keep or remove? | a keep | b remove | keep |", "| S1 |"),
            ("b remove", "b keep"),
            ("(a, add; holds)", "(b, remove; holds)"),
            ("moves changed 0", "moves changed 0, moves changed 2"),
            ("splits 1 of 1", "unsplits 1 of 1"),
            ("Strong:", "Agreements, moves differ:"),
            ("Synthesis: Fable;", "Synthesis: moves changed 2\nSynthesis: Fable;"),
            ("moves changed 0", "moves changed 0.5"),
            ("| S1 | keep or remove? |", "| S1 | x | a remove | b keep | remove |\n| S1 | keep or remove? |"),
            ("new: extra", "new: extra-2"),
            ("a, add; holds", "a add; holds"),
            ("splits 1 of 1", "splits 1 of 1.5"),
            ("Synthesis: Fable;", "Synthesis: Fable; moves changed 0\n Synthesis: moves changed 2;"),
        ],
    )
    def test_an_altered_or_hollow_report_fails(self, tmp_path, monkeypatch, capsys, old, new):
        assert old in REPORT
        code, out = self.run(tmp_path, monkeypatch, capsys, REPORT.replace(old, new))
        assert code == 1, out
        assert out["errors"]

    @pytest.mark.parametrize("drop", ["id", "agreement", "rows"])
    def test_a_malformed_grilled_item_is_an_error_not_a_crash(self, tmp_path, monkeypatch, capsys, drop):
        grilled = json.loads(json.dumps(GRILLED))
        del grilled["items"][0][drop]
        code, out = self.run(tmp_path, monkeypatch, capsys, REPORT, grilled)
        assert code == 1
        assert any("lacks" in e for e in out["errors"])

    def test_an_ungrilled_new_row_is_reported_as_ungrilled(self, tmp_path, monkeypatch, capsys):
        grilled = json.loads(json.dumps(GRILLED))
        del grilled["items"][2]["new"][0]["grill"]
        report = REPORT.replace("holds", "ungrilled").replace("1 held", "0 held").replace("4 ungrilled", "5 ungrilled")
        code, out = self.run(tmp_path, monkeypatch, capsys, report, grilled)
        assert (code, out["errors"]) == (0, [])

    def test_two_new_rows_need_a_line_each(self, tmp_path, monkeypatch, capsys):
        grilled = json.loads(json.dumps(GRILLED))
        grilled["items"][2]["new"].append({"item": "new: other", "lens": "a", "move": "add", "grill": {"verdict": "holds"}})
        report = REPORT.replace("new rows 1 of 1", "new rows 2 of 2")
        code, out = self.run(tmp_path, monkeypatch, capsys, report, grilled)
        assert code == 1
        assert any("new: other is not under New items" in e for e in out["errors"])


def test_the_filled_example_passes_check_report_against_its_grilled_json():
    checker = _load("check_report")
    grilled = json.loads((PANEL / "example-grilled.json").read_text())
    result = checker.check(grilled, (PANEL / "example-report.md").read_text())
    assert result["errors"] == []
    assert result["checked"] == {"splits": [2, 2], "strong": [4, 4], "new rows": [2, 2]}


def _example() -> tuple[ModuleType, Json, str]:
    checker = _load("check_report")
    return checker, json.loads((PANEL / "example-grilled.json").read_text()), (PANEL / "example-report.md").read_text()


def test_a_single_reading_whose_move_was_changed_fails():
    checker, grilled, report = _example()
    assert "lost (change)" in report
    result = checker.check(grilled, report.replace("lost (change)", "carried (stay)"))
    assert any("I1" in e for e in result["errors"])


def test_an_unlisted_single_reading_fails():
    checker, grilled, report = _example()
    result = checker.check(grilled, report.replace("| I1 never expire |", "| I9 never expire |"))
    assert any("I9" in e for e in result["errors"])
    assert any("I1" in e for e in result["errors"])


def test_moves_swapped_between_two_lenses_fail():
    checker, grilled, report = _example()
    old = "intent-engineer widens: allow the owner's dated sentence or `owner silent`. builder-agent-advocate misleads:"
    assert old in report
    swapped = old.replace("widens", "@@").replace("misleads", "widens").replace("@@", "misleads")
    assert any("F2" in e for e in checker.check(grilled, report.replace(old, swapped))["errors"])


def test_a_new_row_cannot_borrow_its_verdict_from_its_own_name():
    checker = _load("check_report")
    row = {"item": "new: payment holds", "lens": "a", "move": "add", "grill": {"verdict": "holds"}}
    grilled = {"items": [{"id": "_new", "new": [row]}]}
    report = "Synthesis: new rows 1 of 1, splits 0 of 0, strong 0 of 0, moves changed 0\nNew items:\nnew: payment holds (a, add; falls)\n"
    result = checker.check(grilled, report)
    assert any("payment holds" in e for e in result["errors"])


_EMPTY = (
    "Synthesis: splits 0 of 0, strong 0 of 0, moves changed 0, new rows 0 of 0\n"
    "Single and open:\n| item | lens | move | settle |\n|---|---|---|---|\n"
)


def _example_errors(_why: str, old: str, new: str) -> list[str]:
    checker, grilled, report = _example()
    assert old in report, old
    return checker.check(grilled, report.replace(old, new))["errors"]  # type: ignore[attr-defined]


def test_a_count_denominator_with_a_thousands_separator_fails():
    assert _example_errors("count", "strong 4 of 4", "strong 4 of 4,000")


def test_a_new_row_cannot_borrow_the_verdict_of_a_second_tuple_on_its_line():
    assert _example_errors("verdict", "widens; holds)", "widens; falls), new: other (intent-engineer, widens; holds)")


def test_a_strong_item_whose_lenses_chose_different_moves_cannot_drop_out_of_moves_differ():
    checker, grilled, report = _example()
    lines = [ln for ln in report.splitlines() if not ln.startswith("| F2 ") or "(strong)" not in ln]
    assert len(lines) < len(report.splitlines())
    errors = checker.check(grilled, "\n".join(lines) + "\n")["errors"]  # type: ignore[attr-defined]
    assert any("F2" in e for e in errors)


def test_a_single_reading_cannot_hide_behind_its_open_lens():
    checker = _load("check_report")
    rows = [{"lens": "a", "move": "stops", "direction": "change"}, {"lens": "b", "move": "blocked", "direction": "open"}]
    grilled = {"items": [{"id": "X", "agreement": "single, 1 open", "rows": rows}]}
    report = _EMPTY + "| X | b | open (blocked) | x |\n"
    assert any("X" in e for e in checker.check(grilled, report)["errors"])


def test_stops_does_not_match_partly_stops():
    checker = _load("check_report")
    rows = [{"lens": "a", "move": "stops", "direction": "change"}]
    grilled = {"items": [{"id": "X", "agreement": "single", "rows": rows}]}
    report = _EMPTY + "| X | a | change (partly stops) | x |\n"
    assert any("X" in e for e in checker.check(grilled, report)["errors"])


def test_a_recommendation_cannot_supply_a_missing_move_in_decisions():
    checker = _load("check_report")
    swapped = REPORT.replace("| S1 | keep or remove? | a keep | b remove | keep |", "| S1 | keep or remove? | a keep | b | remove |")
    assert swapped != REPORT
    assert any("S1" in e for e in checker.check(GRILLED, swapped)["errors"])


def test_a_lens_name_is_matched_as_a_whole_name():
    checker = _load("check_report")
    assert any("S1" in e for e in checker.check(GRILLED, REPORT.replace("a keep", "beta keep"))["errors"])


def test_a_split_position_cannot_borrow_its_move_from_the_question():
    checker = _load("check_report")
    old = "| S1 | keep or remove? | a keep | b remove | keep |"
    new = "| S1 | a keep or b remove? | a remove | b keep | keep |"
    assert old in REPORT
    assert any("S1" in e for e in checker.check(GRILLED, REPORT.replace(old, new))["errors"])


@pytest.mark.parametrize("tail", ["4,000", "4e3", "4\u202f000"])
def test_a_count_denominator_with_a_numeric_tail_fails(tail: str):
    assert _example_errors("count", "strong 4 of 4", f"strong 4 of {tail}")


def test_a_new_row_cannot_borrow_the_verdict_of_a_second_new_item_on_its_line():
    checker = _load("check_report")
    old = "new: extra (a, add; holds)"
    assert old in REPORT
    result = checker.check(GRILLED, REPORT.replace(old, "new: extra (a, add), new: other (a, add; holds)"))
    assert any("extra" in e for e in result["errors"])


def test_strong_cannot_take_an_open_lens_move_as_the_shared_move():
    checker, grilled, report = _example()
    f4 = next(it for it in grilled["items"] if it["id"] == "F4")
    f4["agreement"] = "agree-stay, 1 open"
    f4["rows"].append({"lens": "adversary", "move": "blocked", "direction": "open"})
    report = report.replace("| F4 refs | stay |", "| F4 refs | blocked |")
    assert any("F4" in e and "move was changed" in e for e in checker.check(grilled, report)["errors"])


def test_a_move_swapped_into_the_neighbouring_cell_of_moves_differ_fails():
    checker, grilled, report = _example()
    old = "builder-agent-advocate misleads: the message asks for her words, else status draft. | builder-agent-advocate (text only)."
    new = "builder-agent-advocate helps: the message asks for her words, else status draft. | builder-agent-advocate misleads (text only)."
    assert old in report
    assert any("F2" in e for e in checker.check(grilled, report.replace(old, new))["errors"])


def test_one_single_row_cannot_stand_for_two_lenses():
    checker, grilled, report = _example()
    i1 = next(it for it in grilled["items"] if it["id"] == "I1")
    i1["agreement"] = "single, 1 open"
    i1["rows"].append({"lens": "adversary", "move": "untested", "direction": "open"})
    report = report.replace("| intent-engineer | lost (change) |", "| intent-engineer, adversary | untested, lost |")
    errors = checker.check(grilled, report)["errors"]
    assert any("I1" in e for e in errors)


@pytest.mark.parametrize("move", ["neutral", "widens", "misleads", "costs", "partly stops", "ritual", "blocked"])
def test_every_move_in_the_example_report_is_compared_with_grilled_json(move: str):
    checker, grilled, report = _example()
    other = "helps" if move != "helps" else "neutral"
    lines = report.splitlines()
    hit = [n for n, ln in enumerate(lines) if ln.startswith("|") and re.search(rf"(?<![\w-]){move}(?![\w-])", ln)]
    assert hit, move
    for n in hit:
        mutated = lines.copy()
        mutated[n] = re.sub(rf"(?<![\w-]){move}(?![\w-])", other, lines[n])
        assert checker.check(grilled, "\n".join(mutated) + "\n")["errors"], (move, lines[n])


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("| a keep |", "| a drop: previously a keep |"),
        ("| a keep | b remove |", "| a keep, b remove | b |"),
        ("moves changed 0", "moves changed 0 and moves changed 2"),
        ("| x:1 |", "| x:1 || "),
        ("Decisions (splits):", "Notes:\n| S1 | dup | a keep | b remove | keep |\nDecisions (splits):"),
        ("| G1 | merge | a, b | x:1 |", "| G1 | merge | a, b | x:1 |\n| item | remove | a | x |"),
    ],
)
def test_structured_text_is_never_dropped_silently(old: str, new: str):
    checker = _load("check_report")
    assert old in REPORT, old
    assert checker.check(GRILLED, REPORT.replace(old, new))["errors"]


def test_a_position_cell_may_not_hide_a_second_lens_in_its_prose():
    checker, grilled, report = _example()
    old = "intent-engineer widens:"
    assert old in report
    assert any("F2" in e for e in checker.check(grilled, report.replace(old, "intent-engineer widens and adversary stops:", 1))["errors"])


def test_a_non_strong_agreement_with_differing_moves_cannot_vanish():
    checker, grilled, report = _example()
    f2 = next(it for it in grilled["items"] if it["id"] == "F2")
    f2["strong"] = False
    kept = "\n".join(ln for ln in report.splitlines() if not ln.startswith("| F2 ")) + "\n"
    errors = checker.check(grilled, kept.replace("strong 4 of 4", "strong 3 of 3"))["errors"]
    assert any("F2" in e for e in errors)


def test_the_strong_marker_must_agree_with_the_flag_wherever_it_stands():
    checker, grilled, report = _example()
    f2 = next(it for it in grilled["items"] if it["id"] == "F2")
    f2["strong"] = False
    assert any("F2" in e for e in checker.check(grilled, report.replace("strong 4 of 4", "strong 3 of 3"))["errors"])


def test_an_open_row_that_is_not_called_blocked_cannot_vanish():
    checker, grilled, report = _example()
    h1 = next(it for it in grilled["items"] if it["id"] == "H1")
    h1["rows"][0].update(lens="adversary", move="untested")
    kept = "\n".join(ln for ln in report.splitlines() if not ln.startswith("| H1 ")) + "\n"
    assert any("H1" in e for e in checker.check(grilled, kept)["errors"])


@pytest.mark.parametrize("suffix", ["; blocked", "; holds"])
def test_a_single_row_move_cell_holds_the_move_and_its_direction_only(suffix: str):
    checker, grilled, report = _example()
    assert any("I1" in e for e in checker.check(grilled, report.replace("lost (change)", "lost (change)" + suffix))["errors"])


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("neutral (stay):", "neutral (change):"),
        ("intent-engineer widens:", "intent-engineer widens (stay):"),
        ("moves changed 0", "moves changed 0 and moves changed  2"),
        ("Strong:\n", "new: REQ-1 (adversary, ritual; falls)\nStrong:\n"),
        ("| F3 status |", "| F3 status (strong) |"),
        ("| item | move | lenses | strongest evidence |", "| item | lenses | move | strongest evidence |"),
        ("|---|---|---|---|\n| F4", "|---|\n| F4"),
        ("New items:\n", "New items: none\n"),
    ],
)
def test_a_structured_field_that_differs_from_grilled_json_fails(old: str, new: str):
    checker, grilled, report = _example()
    assert old in report, old
    assert checker.check(grilled, report.replace(old, new, 1))["errors"]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Plain: strong 4", "Plain: strong 99"),
        ("splits 2, single", "splits 3, single"),
        ("single 1, open 1", "single 0, open 1"),
        ("open 1, fallen 0", "open 2, fallen 0"),
        ("fallen 0 (", "fallen 1 ("),
        ("Plain: strong 4,", "Plain: strong 4, strong 5,"),
        ("14 held", "13 held"),
        ("3 weakened", "4 weakened"),
        ("0 fell", "1 fell"),
        ("0 ungrilled", "1 ungrilled"),
        ("including 2 new rows", "including 3 new rows"),
        ("Grilling: 14 held,", "Grilling: 14 held, 14 held,"),
    ],
)
def test_a_wrong_summary_count_fails(old: str, new: str):
    checker, grilled, report = _example()
    assert old in report, old
    assert checker.check(grilled, report.replace(old, new, 1))["errors"]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Plain: strong 4", "Plain: strong 4" + NNBSP + "000"),
        ("0 fell", "1" + NNBSP + "000 fell"),
        ("moves changed 0", "moves changed 0, moves  changed 7"),
        ("including 2 new rows", "including 2 new rows, including  9 new rows"),
        ("| F3 status |", "| F3 status (strong). |"),
        ("Pressure: none", "Pressure: none\n+ new: REQ-1 (adversary, ritual; falls)"),
        ("widens; holds)", "widens; holds), new: REQ-1 (adversary, ritual; falls )"),
    ],
)
def test_odd_spacing_and_punctuation_do_not_hide_a_conflicting_field(old: str, new: str):
    checker, grilled, report = _example()
    assert old in report, old
    assert checker.check(grilled, report.replace(old, new, 1))["errors"]
