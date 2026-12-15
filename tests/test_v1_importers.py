"""In-process removal gates over a fabricated repository (ogy-51ln)."""

from __future__ import annotations

import ast
import os
from contextlib import contextmanager
from typing import TYPE_CHECKING
from unittest.mock import Mock
lazy from pathlib import Path

import pytest
from tools.v1_importers import main

if TYPE_CHECKING:
    from collections.abc import Generator, Iterator


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture(autouse=True)
def target_module(tmp_path: Path) -> None:
    write(tmp_path, "src/ogy/cli.py", "")


@pytest.mark.parametrize(
    "source",
    [
        "import ogy.cli",
        "import os, ogy.cli as command",
        "from ogy import cli as command",
        "from ogy.cli import main",
        "from ogy.cli.child import main",
        "from . import cli",
        "from .cli import main",
        "lazy import ogy.cli",
        "lazy from ogy import cli",
        "lazy from ogy.cli import main",
        "lazy from . import cli",
        "lazy from .cli import main",
        "if False:\n    import ogy.cli",
        "import src.ogy.cli",
        "from src.ogy import cli",
        "lazy import src.ogy.cli",
        "lazy from src.ogy import cli",
    ],
)
def test_main_lists_all_import_forms(tmp_path: Path, capsys: pytest.CaptureFixture[str], source: str) -> None:
    ast.parse(source)  # Python 3.15 parses lazy imports without rewriting their source.
    write(tmp_path, "src/ogy/consumer.py", source)
    write(tmp_path, "tests/consumer.py", "from ogy import cli\nimport ogy.cli")
    write(tmp_path, "tools/consumer.py", "from ogy.cli import *")
    write(tmp_path, "src/ogy/unrelated.py", 'import ogy.client\ns = "import ogy.cli"\n# import ogy.cli')
    write(tmp_path, "elsewhere/ignored.py", "import ogy.cli")
    assert main(["ogy.cli", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == ["src/ogy/consumer.py", "tests/consumer.py", "tools/consumer.py"]
    assert main(["ogy.cli", "--root", str(tmp_path), "--none-ok"]) == 1


@pytest.mark.parametrize("filename", ["src/ogy/nested/consumer.py", "src/ogy/nested/__init__.py"])
@pytest.mark.parametrize(
    "source", ["from .. import cli", "from ..cli import main", "lazy from .. import cli", "lazy from ..cli import main"]
)
def test_parent_relative_imports_resolve_from_the_package(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], filename: str, source: str
) -> None:
    write(tmp_path, filename, source)
    assert main(["ogy.cli", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == [filename]


def test_step_uses_only_its_documented_targets(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path, "src/ogy/model.py", "")
    write(tmp_path, "src/ogy/receipts.py", "")
    write(
        tmp_path,
        "docs/thoughts/v1-retirement.md",
        "## Order (proposal)\n\n1. First.\n   Importer targets: `ogy.cli`, `ogy.model`.\n"
        "2. Second.\n   Importer targets: `ogy.receipts`.\n\n## Keeping this list true\n`ogy.other`\n",
    )
    write(tmp_path, "src/ogy/one.py", "from .cli import run")
    write(tmp_path, "tests/two.py", "from ogy import model")
    write(tmp_path, "tools/three.py", "import ogy.receipts")
    assert main(["1", "--root", str(tmp_path), "--none-ok"]) == 1
    assert capsys.readouterr().out.splitlines() == ["src/ogy/one.py", "tests/two.py"]
    assert main(["2", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == ["tools/three.py"]
    with pytest.raises(SystemExit) as unknown:
        main(["3", "--root", str(tmp_path)])
    assert unknown.value.code == 2


def test_none_ok_is_green_after_the_last_import_is_removed(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path, "src/ogy/consumer.py", "import ogy.client")
    assert main(["ogy.cli", "--root", str(tmp_path), "--none-ok"]) == 0
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("shape", ["missing", "empty", "file", "src-file"])
def test_invalid_scan_roots_are_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str], shape: str) -> None:
    root = tmp_path / "root"
    if shape == "file":
        root.write_text("not a repository", encoding="utf-8")
    elif shape != "missing":
        root.mkdir()
        if shape == "src-file":
            (root / "src").touch()
    with pytest.raises(SystemExit) as refused:
        main(["ogy.cli", "--root", str(root), "--none-ok"])
    assert refused.value.code == 2
    assert "root" in capsys.readouterr().err


@pytest.mark.parametrize(
    "declaration",
    [
        "`ogy.cli`, ogy.model.",
        "`ogy.cli`,\n   `ogy.model`.",
        "`ogy.cli`\n   `ogy.model`.",
        "`ogy.cli`,",
        "`ogy.cli`, `ogy.model",
        "`ogy.cli` garbage.",
        "`ogy.cli`.\n   Importer targets: `ogy.model`.",
        "\n   `ogy.model`.\n   Importer targets: `ogy.cli`.",
        "`ogy.cli`.\n1. Duplicate.\n   Importer targets: `ogy.model`.",
        "`ogy.cli`.\n1. Duplicate without declaration.",
    ],
)
def test_malformed_step_targets_are_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str], declaration: str) -> None:
    write(tmp_path, "src/ogy/consumer.py", "import ogy.client")
    text = f"## Order\n1. First.\n   Importer targets: {declaration}\n".replace("targets: \n", "targets:\n")
    write(tmp_path, "docs/thoughts/v1-retirement.md", text)
    with pytest.raises(SystemExit) as refused:
        main(["1", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2
    assert "Importer targets" in capsys.readouterr().err


def test_unparseable_python_is_reported_instead_of_skipped(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path, "tests/broken.py", "def broken(")
    with pytest.raises(SystemExit) as broken:
        main(["ogy.cli", "--root", str(tmp_path), "--none-ok"])
    assert broken.value.code == 2
    assert "broken.py" in capsys.readouterr().err


@pytest.mark.parametrize("source", ["return 1", "def duplicate(a, a): pass"])
def test_scan_only_requires_python_to_parse(tmp_path: Path, source: str) -> None:
    write(tmp_path, "tests/parses.py", source + "\nimport ogy.cli")
    assert main(["ogy.cli", "--root", str(tmp_path), "--none-ok"]) == 1


@pytest.mark.parametrize("folder", ["src", "tests", "tools"])
def test_directory_enumeration_errors_refuse_incomplete_scans(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, folder: str
) -> None:
    write(tmp_path, f"{folder}/consumer.py", "import ogy.cli")

    scan = os.scandir

    @contextmanager
    def failed_scan(root: Path) -> Generator[Iterator[os.DirEntry[str]]]:
        if Path(root).name == "unreadable":
            raise PermissionError(13, "cannot enumerate directory", str(root))
        with scan(root) as entries:
            yield entries

    (tmp_path / folder / "unreadable").mkdir()
    monkeypatch.setattr("os.scandir", failed_scan)
    with pytest.raises(SystemExit) as refused:
        main(["ogy.cli", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2
    output = capsys.readouterr()
    assert "unreadable" in output.err
    assert output.out == ""


def test_entry_classification_errors_refuse_incomplete_scans(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write(tmp_path, "src/ogy/hidden/consumer.py", "import ogy.cli")
    scan = os.scandir

    @contextmanager
    def failed_scan(root: Path) -> Generator[Iterator[os.DirEntry[str]]]:
        with scan(root) as entries:
            wrapped = []
            for entry in entries:
                proxy = Mock(wraps=entry)
                proxy.path = entry.path
                proxy.name = entry.name
                if entry.name == "hidden":
                    proxy.is_dir.side_effect = PermissionError(13, "cannot classify directory", entry.path)
                wrapped.append(proxy)
            yield iter(wrapped)

    monkeypatch.setattr("os.scandir", failed_scan)
    with pytest.raises(SystemExit) as refused:
        main(["ogy.cli", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2


@pytest.mark.parametrize(
    "prefix", ["Importer targets :", "importer targets:", "IMPORTER TARGETS  :", "Importer  targets:", "Importer\ttargets:"]
)
def test_declaration_like_lines_cannot_hide_before_a_valid_declaration(tmp_path: Path, prefix: str) -> None:
    write(tmp_path, "src/ogy/consumer.py", "import ogy.client")
    write(tmp_path, "docs/thoughts/v1-retirement.md", f"## Order\n2. Second.\n   {prefix} `ogy.model`.\n   Importer targets: `ogy.cli`.\n")
    with pytest.raises(SystemExit) as refused:
        main(["2", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2


@pytest.mark.parametrize("heading", ["## Order", "##  Order", "##\tOrder", "## order", "  ## Order"])
def test_multiple_order_sections_are_ambiguous(tmp_path: Path, heading: str) -> None:
    write(tmp_path, "src/ogy/consumer.py", "import ogy.model")
    write(
        tmp_path,
        "docs/thoughts/v1-retirement.md",
        f"## Order\n2. First.\n   Importer targets: `ogy.cli`.\n{heading}\n2. Other.\n   Importer targets: `ogy.model`.\n",
    )
    with pytest.raises(SystemExit) as refused:
        main(["2", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2


@pytest.mark.parametrize("shape", ["file", "directory", "broken"])
def test_symlinks_are_not_source(tmp_path: Path, capsys: pytest.CaptureFixture[str], shape: str) -> None:
    write(tmp_path, "src/ogy/consumer.py", "import ogy.cli")
    target = tmp_path / "outside"
    if shape == "file":
        target.write_text("invalid python (", encoding="utf-8")
    elif shape == "directory":
        write(tmp_path, "outside/broken.py", "invalid python (")
    (tmp_path / "src/ogy/linked.py").symlink_to(target, target_is_directory=shape == "directory")
    assert main(["ogy.cli", "--root", str(tmp_path), "--none-ok"]) == 1
    assert capsys.readouterr().out.splitlines() == ["src/ogy/consumer.py"]


@pytest.mark.parametrize("retired", [False, True])
def test_real_repository_scan_remains_structurally_valid_after_retirement(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, retired: bool
) -> None:
    root = Path(__file__).resolve().parents[1]
    read_text = Path.read_text

    def after_retirement(path: Path, encoding: str | None = None, errors: str | None = None) -> str:
        if retired and path in {root / "src/ogy/entry.py", root / "src/ogy/mcp_server.py"}:
            return ""
        return read_text(path, encoding=encoding, errors=errors)

    monkeypatch.setattr(Path, "read_text", after_retirement)
    assert main(["ogy.cli", "--root", str(root), "--none-ok"]) in {0, 1}
    paths = capsys.readouterr().out.splitlines()
    assert paths == sorted(set(paths))
    write(tmp_path, "src/ogy/fresh.py", "")
    write(tmp_path, "src/ogy/consumer.py", "import ogy.fresh")
    assert main(["ogy.fresh", "--root", str(tmp_path), "--none-ok"]) == 1
    assert capsys.readouterr().out.splitlines() == ["src/ogy/consumer.py"]


@pytest.mark.parametrize("indent", [" ", "  ", "   ", "\t"])
def test_indented_duplicate_steps_are_refused(tmp_path: Path, indent: str) -> None:
    write(tmp_path, "src/ogy/entry.py", "")
    write(tmp_path, "src/ogy/__main__.py", "")
    write(tmp_path, "src/ogy/consumer.py", "import ogy.entry")
    write(
        tmp_path,
        "docs/thoughts/v1-retirement.md",
        f"## Order\n{indent}1. First.\n{indent}   Importer targets: `ogy.entry`.\n1. Duplicate.\n   Importer targets: `ogy.__main__`.\n",
    )
    with pytest.raises(SystemExit) as refused:
        main(["1", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2


@pytest.mark.parametrize("next_step", ["  2.", "\t2.", "2)", "-", "1)"])
def test_step_boundaries_and_unknown_shapes_fail_closed(tmp_path: Path, next_step: str) -> None:
    write(
        tmp_path,
        "docs/thoughts/v1-retirement.md",
        f"## Order\n1. First without targets.\n{next_step} Other.\n   Importer targets: `ogy.cli`.\n",
    )
    with pytest.raises(SystemExit) as refused:
        main(["1", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2


@pytest.mark.parametrize("target", ["ogy.entyr", "ogy.missing", "ogy.class"])
def test_step_targets_require_existing_modules(tmp_path: Path, target: str) -> None:
    write(tmp_path, "docs/thoughts/v1-retirement.md", f"## Order\n1. First.\n   Importer targets: `ogy.cli`, `{target}`.\n")
    with pytest.raises(SystemExit) as refused:
        main(["1", "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2


@pytest.mark.parametrize("indent", [" ", "  ", "   ", "\t"])
def test_indented_steps_keep_their_own_targets(tmp_path: Path, capsys: pytest.CaptureFixture[str], indent: str) -> None:
    write(tmp_path, "src/ogy/model/__init__.py", "")
    write(tmp_path, "src/ogy/consumer.py", "import ogy.cli")
    write(
        tmp_path,
        "docs/thoughts/v1-retirement.md",
        f"## Order\n{indent}1. First.\n{indent}   Importer targets: `ogy.cli`.\n"
        f"{indent}2. Second.\n{indent}   Importer targets: `ogy.model`.\n",
    )
    assert main(["1", "--root", str(tmp_path), "--none-ok"]) == 1
    assert capsys.readouterr().out.splitlines() == ["src/ogy/consumer.py"]
    assert main(["2", "--root", str(tmp_path), "--none-ok"]) == 0
    assert capsys.readouterr().out == ""


def test_explicit_package_init_target_finds_package_imports(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path, "src/ogy/web/__init__.py", "")
    write(tmp_path, "src/ogy/consumer.py", "import ogy.web")
    assert main(["ogy.web.__init__", "--root", str(tmp_path), "--none-ok"]) == 1
    assert capsys.readouterr().out.splitlines() == ["src/ogy/consumer.py"]


@pytest.mark.parametrize("folder", ["tests", "tools"])
def test_relative_imports_outside_source_are_not_ogy_modules(tmp_path: Path, capsys: pytest.CaptureFixture[str], folder: str) -> None:
    write(tmp_path, f"{folder}/consumer.py", "from . import cli\nfrom .ogy import cli")
    assert main(["ogy.cli", "--root", str(tmp_path), "--none-ok"]) == 0
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("target", ["ogy/cli.py", "1.", "ogy..cli", "ogy.missing", "ogy.cli-extra", "ogy.1cli"])
def test_invalid_or_absent_direct_modules_are_refused(tmp_path: Path, target: str) -> None:
    write(tmp_path, "src/ogy/consumer.py", "import ogy.client")
    with pytest.raises(SystemExit) as refused:
        main([target, "--root", str(tmp_path), "--none-ok"])
    assert refused.value.code == 2


def test_help_and_unknown_flags_work_without_reading_a_tree(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as helped:
        main(["--help"])
    assert helped.value.code == 0
    assert "--none-ok" in capsys.readouterr().out
    for flag in ["--unknown", "--none"]:
        with pytest.raises(SystemExit) as refused:
            main(["ogy.cli", flag])
        assert refused.value.code == 2
