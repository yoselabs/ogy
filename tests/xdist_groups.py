"""Bridge xdist 3.8's legacy node IDs to pytest 9.2's structured IDs.

Remove when xdist writes the structured ID itself. Only loadgroup workers
receive the legacy suffix; the default gate scheduler remains load.
"""

lazy from collections.abc import Generator, Iterator

import pytest
from _pytest.nodeid import NodeId

ORIGINAL = pytest.StashKey[NodeId]()
GROUPED = pytest.StashKey[str]()


def pytest_configure(config: pytest.Config) -> None:
    config.pluginmanager.register(CrashIdentities())


class CrashIdentities:
    def __init__(self) -> None:
        self.originals: dict[str, str] = {}

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        for key, value in report.user_properties:
            if key == "ogy_grouped_nodeid":
                self.originals[str(value)] = report.nodeid

    @pytest.hookimpl(optionalhook=True, tryfirst=True)
    def pytest_handlecrashitem(self, crashitem: str, report: pytest.TestReport) -> None:
        # Setup/call reports transfer the worker's explicit identity before a
        # later crash can override a green proof. Never parse the group label.
        report.nodeid = self.originals.get(crashitem, crashitem)


@pytest.hookimpl(wrapper=True)
def pytest_collection_modifyitems(items: list[pytest.Item]) -> Iterator[None]:
    yield
    for item in items:
        legacy = getattr(item, "_nodeid", item.nodeid)
        if legacy != item.nodeid and legacy.startswith(item.nodeid + "@"):
            item.stash[ORIGINAL] = item.id
            item.stash[GROUPED] = legacy
            item._id = type(item.id).parse(legacy)


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_protocol(item: pytest.Item) -> None:
    # xdist has already sent grouped collection IDs and schedules by index now.
    # Restore before pytest creates reports (including its real JUnit conversion).
    if ORIGINAL in item.stash:
        item._id = item.stash[ORIGINAL]
        item.__dict__["_nodeid"] = item.nodeid


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    report = yield
    if GROUPED in item.stash:
        report.user_properties.append(("ogy_grouped_nodeid", item.stash[GROUPED]))
    return report
