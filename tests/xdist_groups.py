"""Bridge xdist 3.8's legacy node IDs to pytest 9.2's structured IDs.

Remove when xdist writes the structured ID itself. Only loadgroup workers
receive the legacy suffix; the default gate scheduler remains load.
"""

lazy from collections.abc import Iterator

import pytest


@pytest.hookimpl(wrapper=True)
def pytest_collection_modifyitems(items: list[pytest.Item]) -> Iterator[None]:
    yield
    for item in items:
        legacy = getattr(item, "_nodeid", item.nodeid)
        if legacy != item.nodeid and legacy.startswith(item.nodeid + "@"):
            item._id = type(item.id).parse(legacy)
