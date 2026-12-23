"""One copy of the base (decision/one-copy-of-the-base): CLI and MCP agree before and after a write; no stray file in a base."""

import asyncio
import re
from pathlib import Path
from shutil import copytree

import pytest
from tests.adapters.test_mcp_v3 import PET_SHOP
from tests.conftest import commit, init_repo

from ogy.adapters import cli as v3_cli
from ogy.adapters.mcp_server import build_v3

REPO = Path(__file__).parents[2]
BASES = [REPO / "docs/kb", *sorted(path.parent for path in (REPO / "tests/fixtures/v3").glob("*/base.yml"))]
READS = [("check", []), ("show", ["--view", "context"]), ("show", ["--view", "readback"])]
# The only modules that name `base.yml`: the readers/writers of the base and the checker that labels its load error.
BASE_FILE_NAMERS = {"snapshot.py", "path_inspection.py", "storage_lock.py", "checks.py"}


def mcp_answer(home: Path, verb: str, extra: list[str]) -> dict[str, object]:
    arguments: dict[str, object] = {"directory": str(home)}
    if verb == "show":
        arguments["view"] = extra[1]
    answered = asyncio.run(build_v3(home).call_tool(verb, arguments)).structured_content
    assert answered is not None
    return answered


def surfaces_agree(home: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for verb, extra in READS:
        code = v3_cli.run([verb, *extra, str(home), "--repo", str(home)])
        expected = capsys.readouterr().out.rstrip("\n")
        answered = mcp_answer(home, verb, extra)
        assert answered == {"exit_code": code, "output": expected}, verb


def test_cli_and_mcp_read_the_same_copy_before_and_after_a_write(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    home = init_repo(tmp_path)
    copytree(PET_SHOP, home, dirs_exist_ok=True)
    commit(home, "baseline")
    surfaces_agree(home, capsys)
    hold = home / "entries/parameter/hold.yml"
    hold.write_text(hold.read_text().replace("value: 3", "value: 5"))
    surfaces_agree(home, capsys)


def stray_files(base: Path) -> list[Path]:
    """Files in a base that are not `base.yml`, an entry, or history."""
    allowed_top = {"base.yml", "entries"}
    found = [path for path in base.iterdir() if path.name not in allowed_top and path.suffix != ".md"]
    found += [path for path in (base / "entries").rglob("*") if path.is_file() and path.suffix != ".yml"]
    return sorted(found)


@pytest.mark.parametrize("base", BASES, ids=lambda base: base.name)
def test_no_base_holds_a_second_copy_or_cache(base: Path) -> None:
    assert stray_files(base) == []


def test_the_stray_file_scan_sees_a_cache(tmp_path: Path) -> None:
    base = copytree(PET_SHOP, tmp_path / "shop")
    assert stray_files(base) == []
    (base / "entries/.cache.json").write_text("{}")
    (base / "board.yml").write_text("a: b\n")
    assert {path.name for path in stray_files(base)} == {".cache.json", "board.yml"}


def test_only_the_storage_modules_name_the_base_file() -> None:
    namers = {path.name for path in (REPO / "src/ogy").glob("*.py") if re.search(r"""["']base\.yml["']""", path.read_text())}
    assert namers <= BASE_FILE_NAMERS, namers - BASE_FILE_NAMERS
