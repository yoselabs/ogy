"""Bridge xdist 3.8's legacy node IDs to pytest 9.2's structured IDs.

Remove when xdist writes the structured ID itself. Only loadgroup workers
receive the legacy suffix; the default gate scheduler remains load.
"""

lazy from collections.abc import Iterator

import pytest
from _pytest.nodeid import NodeId

ORIGINAL = pytest.StashKey[NodeId]()


@pytest.hookimpl(wrapper=True)
def pytest_collection_modifyitems(items: list[pytest.Item]) -> Iterator[None]:
    yield
    for item in items:
        legacy = getattr(item, "_nodeid", item.nodeid)
        if legacy != item.nodeid and legacy.startswith(item.nodeid + "@"):
            item.stash[ORIGINAL] = item.id
            item._id = type(item.id).parse(legacy)


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_protocol(item: pytest.Item) -> None:
    # xdist has already sent grouped collection IDs and schedules by index now.
    # Restore before pytest creates reports (including its real JUnit conversion).
    if ORIGINAL in item.stash:
        item._id = item.stash[ORIGINAL]
        item.__dict__["_nodeid"] = item.nodeid


@pytest.hookimpl(optionalhook=True, tryfirst=True)
def pytest_handlecrashitem(crashitem: str, report: pytest.TestReport) -> None:
    # The controller builds crash reports from grouped collection IDs, bypassing
    # the worker protocol. Use the raw ID: parsing a suffixed parameter adds ']'.
    if crashitem.rfind("@") > crashitem.rfind("]"):
        report.nodeid = crashitem.rsplit("@", 1)[0]
