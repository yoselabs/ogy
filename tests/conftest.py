"""Small knowledge bases written into a temporary folder, read with the software ontology."""

import json
import os
import re
import shutil
import tempfile
from copy import deepcopy
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING
lazy from pathlib import Path

import any_yaml
import pytest
from git_porcelain import run_git
from git_porcelain.testing import apply_hermetic_env

from ogy import built, cli, stamping
from ogy.check import check
from ogy.model import Problem, parse_address
from ogy.ontology import Ontology, fitted, packaged
from ogy.snapshot import Snapshot, load
from ogy.source import KB_DIR, WorktreeSource
lazy from ogy.declared import Declared
lazy from ogy.model import Address

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, Sequence

pytest_plugins = ["tests.v3_protection", "tests.session_timing", "tests.xdist_groups"]


@pytest.fixture(scope="session")
def v3_fixtures(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of `tests/fixtures/v3` for this worker: the CLI takes an exclusive lock on the folder it reads, so two workers reading
    the shared fixture at once get "base busy" (ogy-6vmo). Tests that run the CLI on a fixture read this copy."""
    copy = tmp_path_factory.mktemp("v3-fixtures") / "v3"
    shutil.copytree(Path(__file__).parent / "fixtures" / "v3", copy)
    return copy


@pytest.fixture(scope="session")
def t1_capture(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of `evals/T1-capture` for this worker, for the same reason as `v3_fixtures` (ogy-6vmo)."""
    copy = tmp_path_factory.mktemp("t1-capture") / "T1-capture"
    shutil.copytree(Path(__file__).parents[1] / "evals/T1-capture", copy)
    return copy


@pytest.fixture(scope="session", autouse=True)
def private_temporary_folder(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """The session's own temporary folder (`TMPDIR`, `tempfile`): a test that makes a `tmp*` folder and leaves it fails the session at
    its end, instead of filling the shared RAM disk (ogy-x2sn). Under xdist each worker has its own."""
    folder = tmp_path_factory.mktemp("temporary")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("TMPDIR", str(folder))
        patch.setattr(tempfile, "tempdir", str(folder))
        yield folder
    left = sorted(path.name for path in folder.iterdir())
    assert not left, f"tests left {len(left)} entries in the temporary folder (use tmp_path, or clean up): {left[:10]}"


REASON = "constitution/principle/reason"  # the principle a test decision cites in `because` (decision-names-its-reasons)
SOURCE = "code:app.py#lend"  # the repository fixture's one Python file
CODE = "def lend():\n    return True\n"
AGREED = "{at: '2026-11-12T10:05:00+01:00', where: 'ai:claude/1', said: Members sign in, hash: 000000000000}"
SIGN_IN = """\
says: A member is signed in.
because: [product/app/decision/sign-in]
start: ask
steps:
  ask:
    says: The member asks.
    actor: product/app/actor/member
    choices:
      go: {label: Sign in, then: done}
ends:
  done: {result: success, says: The member is signed in.}
"""

AREAS: dict[str, str] = {
    "product/app/area.yml": "says: What members of the tool library do.\n",
    "software/app/area.yml": "says: The pages and operations that serve the members.\n",
    "product/shared/area.yml": "says: What two areas of the product use.\n",
}
GOOD: dict[str, str] = {
    **AREAS,
    "product/app/actors.yml": "- {id: member, says: A person who borrows., nature: human}\n",
    "product/app/workflow/sign-in.yml": SIGN_IN,
    "product/app/interface/sign-in-page.yml": (
        "says: The sign-in page.\nform: web\nserves: [product/app/workflow/sign-in/step/ask]\nbecause: [product/app/decision/sign-in]\n"
    ),
    "product/app/decision/sign-in.yml": (
        "question: Do members sign in?\noptions:\n  members: {label: Members sign in}\n  anyone: {label: Anyone borrows}\n"
        "proposal: {chose: members, why: Loans need a member.}\n"
        "answers: [{chose: members, said: Members sign in, at: '2026-11-12T10:05:00+01:00', where: 'ai:claude/1'}]\n"
    ),
}


@dataclass
class Kb:
    """A knowledge base on disk: its snapshot and the findings of `ogy check`."""

    snapshot: Snapshot
    source: WorktreeSource

    def repo(self) -> Path:
        """The same files as a repository the command line reads: its knowledge base is the folder `docs/kb` under it."""
        home = self.source.root.with_name(self.source.root.name + "-repo")
        shutil.copytree(self.source.root, home / KB_DIR)
        return home

    def findings(self, *, evidence: bool = False, landing: bool = False, started: bool = False) -> set[tuple[Problem, str]]:
        """The findings; `no-evidence` only with `evidence=True` and `never-started` (nothing starts a workflow) only with
        `started=True`, so a test of one rule does not carry a `src` on every entry or a root for every workflow."""
        found = check(self.snapshot, self.source, landing=landing)
        hidden = {problem for problem, shown in ((Problem.NO_EVIDENCE, evidence), (Problem.NEVER_STARTED, started)) if not shown}
        return {(item.problem, str(item.address) if item.address else item.path) for item in found if item.problem not in hidden}


def declared(*layers: str) -> Declared:
    """The software ontology's `ontology.yml`, with other layers when given: for a few kinds written in a test."""
    found = packaged().declared
    return found.model_copy(update={"layers": layers}) if layers else found


def python() -> Ontology:
    """The shipped ontology fitted with the suffixes a Python repository declares in its ogy.yml (`FILES`)."""
    return fitted(packaged(), {"code": (".py",)}, (".py",))


@pytest.fixture
def ontology() -> Ontology:
    return python()


@pytest.fixture(scope="session")
def yaml_loader() -> Callable[[str], object]:
    return cache(any_yaml.load)


@pytest.fixture
def cached_yaml(monkeypatch: pytest.MonkeyPatch, yaml_loader: Callable[[str], object]) -> None:
    """Reuse parsing by full content in read-heavy scenarios; every caller still gets fresh mutable data."""
    monkeypatch.setattr(any_yaml, "load", lambda text: deepcopy(yaml_loader(text)))


@pytest.fixture
def kb(tmp_path: Path, ontology: Ontology) -> Callable[[Mapping[str, str | None] | None], Kb]:
    """`kb(changes)` writes the good base with `{path: text}` added or replaced (`None` leaves a file out), and reads it."""

    def make(changes: Mapping[str, str | None] | None = None) -> Kb:
        wanted = {**GOOD, **(changes or {})}
        for rel, text in wanted.items():
            if text is not None:
                (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
                (tmp_path / rel).write_text(text)
        source = WorktreeSource(tmp_path, "")
        return Kb(load(source, ontology), source)

    return make


IDENTITY = ("-c", "user.name=ogy-test", "-c", "user.email=test@ogy.invalid", "-c", "commit.gpgsign=false")


def isolate_git(monkeypatch: pytest.MonkeyPatch, ceiling: Path) -> None:
    """Keep every Git call, including discovery outside a repository, inside the test's sandbox."""
    apply_hermetic_env(
        monkeypatch,
        config={
            "user.name": "ogy-test",
            "user.email": "test@ogy.invalid",
            "commit.gpgsign": "false",
            "init.defaultBranch": "main",
            "init.templateDir": "",
        },
    )
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", os.devnull)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(ceiling))


@pytest.fixture(autouse=True)
def git_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    isolate_git(monkeypatch, tmp_path.parent)


def init_repo(root: Path, branch: str = "main") -> Path:
    """Create an empty repository under the isolated Git environment, with hooks available locally."""
    run_git(root, "init", "-q", "-b", branch, ambient=os.environ)
    return root


FILES = {
    "ogy.yml": "land: main\nevidence: {code: [.py]}\nproof: [.py]\n",  # what `ogy init` records on main, and the suffixes
    **{f"docs/kb/{rel}": text for rel, text in AREAS.items()},
    "app.py": CODE,
    "docs/kb/constitution/principles.yml": (
        "- {id: reason, says: Tests give a reason., "
        "agreed: {at: '2026-11-12T10:05:00+01:00', where: 'ai:claude/1', said: Yes, hash: a8b74a781645}}\n"
    ),
    "docs/kb/product/app/actors.yml": "- {id: member, says: A person who borrows., nature: human, src: ['code:app.py#lend']}\n",
    "docs/kb/product/app/quantities.yml": "- {id: fee, says: The fee., is: 2, unit: EUR, src: ['code:app.py#lend']}\n",
    "docs/kb/product/app/interface/page.yml": (
        "says: The page.\nform: web\nserves: [product/app/workflow/borrow/step/ask]\nsrc: ['code:app.py#lend']\n"
    ),
    "docs/kb/product/app/workflow/borrow.yml": """\
says: A tool is lent.
src: ['code:app.py#lend']
start: ask
steps:
  ask:
    says: The member asks.
    actor: product/app/actor/member
    choices:
      go:
        label: Borrow
        then: done
        effects: [{do: tell, "on": product/app/actor/member}]
    timeout: {after: product/app/quantity/fee, then: done}
ends:
  done: {result: success, says: The tool is lent.}
""",
    "docs/kb/software/app/handler/lend.yml": (
        "says: Lends.\nperforms: [product/app/workflow/borrow/step/ask/choice/go]\nsrc: ['code:app.py#lend']\n"
    ),
}


def commit(repo: Path, message: str) -> str:
    run_git(repo, *IDENTITY, "add", "-A", ambient=os.environ)
    run_git(repo, *IDENTITY, "commit", "-q", "-m", message, ambient=os.environ)
    return run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    init_repo(tmp_path)
    for rel, text in FILES.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    commit(tmp_path, "first")
    return tmp_path


def ogy(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return cli.run(["--repo", str(repo), *argv])


SHOWN = re.compile(r", fingerprint ([0-9a-f]+)\)$")


def printed(repo: Path, address: str) -> str | None:
    """The fingerprint `ogy show` prints for an entry, or None when it does not exist."""
    code, lines = cli.run(["--repo", str(repo), "show", address])
    found = SHOWN.search(lines[0]) if code == cli.OK and lines else None
    return found.group(1) if found else None


def seen(repo: Path, address: str) -> str:
    """What a writer names when it answers or updates an entry, as an agent does after reading it with `ogy show`
    (software/ontology/rule/claim-names-what-was-shown)."""
    found = printed(repo, address)
    assert found is not None, address
    return found


def shown(repo: Path, records: list[dict[str, object]]) -> list[dict[str, object]]:
    """The records as a writer sends them after reading: each one for an existing address names the fingerprint it was shown."""
    return [
        {**record, "seen": found} if "seen" not in record and (found := printed(repo, str(record.get("address")))) else record
        for record in records
    ]


def as_shown(repo: Path, argv: Sequence[str]) -> list[str]:
    """An `answer` or `put` command line as an agent sends it after reading what it changes with `ogy show`: the answer names
    the decision's fingerprint (`--seen`), each put record for an existing address its own (`seen`). For a test of something
    else; tests of the claim itself call `ogy` with what they mean."""
    found = [*argv]
    at = next((index for index, arg in enumerate(found) if arg in ("answer", "put")), None)
    if at is None:
        return found
    if found[at] == "answer":
        shown_print = printed(repo, found[at + 1]) or "0" * 12  # no such decision: ogy says so before it reads the fingerprint
        return found if "--seen" in found else [*found[: at + 2], "--seen", shown_print, *found[at + 2 :]]
    for index in range(at + 1, len(found)):
        if found[index].startswith("--") or found[index - 1] in ("--why", "--file"):
            continue
        try:
            data = any_yaml.load(found[index])
        except any_yaml.YAMLError:
            continue  # a test of a record that does not parse
        records = [*data] if isinstance(data, list) else [data]
        mappings = [item for item in records if isinstance(item, dict)]
        named = shown(repo, mappings) if len(mappings) == len(records) else mappings
        if named != mappings:  # a record that needs no `seen` goes as the test wrote it (YAML, a bare mapping)
            found[index] = json.dumps(named, default=str)
    return found


def write(repo: Path, *argv: str) -> tuple[int, list[str]]:
    """`ogy` with an `answer` or `put` sent as an agent sends it after reading (`as_shown`)."""
    return cli.run(["--repo", str(repo), *as_shown(repo, argv)])


DO_NOW = ("do now (", "waiting on the owner, not stopping: ")  # the lines `ogy.donow` ends work and every write with


def quiet(result: tuple[int, list[str]]) -> tuple[int, list[str]]:
    """The output without the do-now line and its side line (decision product/inspection/decision/do-now), for a test of
    something else; tests/test_do_now.py reads them."""
    code, lines = result
    return code, [line for line in lines if not line.startswith(DO_NOW)]


def wrote(result: tuple[int, list[str]]) -> tuple[int, list[str]]:
    """A write's own lines, without the `next` lines that say what the written entries still owe (next-on-write) and the
    do-now lines."""
    code, lines = quiet(result)
    return code, [line for line in lines if not line.startswith("  next ")]


def entry(snapshot: Snapshot, text: str) -> Address:
    """The address of an entry the snapshot holds."""
    found = snapshot.resolve(text)
    assert found is not None, text
    return found


def address_of(text: str, kinds: Ontology) -> Address:
    """The address a text names under the kinds."""
    found = parse_address(text, kinds)
    assert found is not None, text
    return found


def dig(value: object, *keys: str) -> object:
    """The value under nested mapping keys."""
    for key in keys:
        assert isinstance(value, dict), key
        value = value[key]
    return value


def line_for(snapshot: Snapshot, address: Address | str, repo: Path | None = None) -> built.Line:
    """The built line of an entry as a test run writes it: with the repository (`repo`) the receipts of the files it cites, without
    one no file is read and so no receipt is written (an entry that cites a place then owes a row)."""
    found = address if not isinstance(address, str) else entry(snapshot, address)

    def read(path: str, rev: str | None = None) -> str | None:
        file = None if repo is None or rev is not None else repo / path
        return file.read_text() if file is not None and file.is_file() else None

    return stamping.line_of(snapshot, read, found)


@pytest.fixture
def selected_repo(repo):
    entry = repo / "entries/area/constitution.yml"
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    sha = commit(repo, "v3 repository selection")
    return repo, sha
