lazy from collections.abc import Iterator, Sequence

import pytest
from _pytest.nodeid import NodeId

ORIGINAL = pytest.StashKey[NodeId]()


def pytest_configure(config: pytest.Config) -> None:
    if config.getoption("dist", "no") == "loadgroup":
        config.pluginmanager.register(CrashIdentities())


class CrashIdentities:
    def __init__(self) -> None:
        self.originals: dict[str, str] = {}

    @pytest.hookimpl(optionalhook=True)
    def pytest_xdist_node_collection_finished(self, ids: Sequence[str]) -> None:
        for nodeid in ids:
            length, _, legacy = nodeid.partition(":")
            original, label = legacy[: int(length)], legacy[int(length) :].removeprefix("@")
            self.originals[nodeid] = original
            if any(char in label for char in "@[]"):
                pytest.exit(_refusal(original, label), returncode=pytest.ExitCode.USAGE_ERROR)

    @pytest.hookimpl(optionalhook=True, wrapper=True, tryfirst=True)
    def pytest_handlecrashitem(self, crashitem: str, report: pytest.TestReport) -> Iterator[None]:
        yield
        report.nodeid = self.originals[crashitem]
        report.outcome = "failed"


def _refuse_ambiguous_group(item: pytest.Item) -> None:
    for marker in item.iter_markers("xdist_group"):
        name = str(marker.args[0] if marker.args else marker.kwargs.get("name", ""))
        if any(char in name for char in "@[]"):
            raise pytest.UsageError(_refusal(item.nodeid, name))


def _refusal(nodeid: str, name: str) -> str:
    return f"{nodeid}: xdist_group name {name!r} must not contain '@', '[' or ']'"


@pytest.hookimpl(wrapper=True)
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> Iterator[None]:
    yield
    if config.getoption("loadgroup", default=False):
        for item in items:
            legacy = getattr(item, "_nodeid", item.nodeid)
            item.stash[ORIGINAL] = item.id
            item._id = type(item.id).parse(f"{len(item.nodeid)}:{legacy}")
    if not hasattr(config, "workerinput"):
        for item in items:
            _refuse_ambiguous_group(item)


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_protocol(item: pytest.Item) -> None:
    if ORIGINAL in item.stash:
        item._id = item.stash[ORIGINAL]
        item.__dict__["_nodeid"] = item.nodeid
