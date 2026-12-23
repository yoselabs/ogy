"""One reference entry of a kind, read from the v3 tool-library fixture that ships with the package (ogy-dbmy5).

The fixture (`tests/fixtures/v3/tool-library/entries`, written through `put`, every kind present) is the one example store:
`ogy/reference/tool-library-v3` is a link to it that the wheel and the sdist resolve into files, so the example reads
the same in any repository and `tests/entries/test_v3_fixture_coverage.py` keeps proving it complete.
"""

from __future__ import annotations

from importlib.resources import files

LIMIT = 30  # lines of the example, its closing `# ...` line included
CASE = "tool-library"


def example_text(kind: str) -> str:
    """The first entry of `kind` in address order, as the base stores it; empty when the case has none."""
    folder = files("ogy").joinpath("reference", f"{CASE}-v3", kind)
    try:
        entries = sorted((item for item in folder.iterdir() if item.name.endswith(".yml")), key=lambda item: item.name)
    except FileNotFoundError:
        return ""
    if not entries:
        return ""
    lines = entries[0].read_text(encoding="utf-8").splitlines()
    if len(lines) > LIMIT:
        lines = [*lines[: LIMIT - 1], f"# ... {len(lines) - LIMIT + 1} more lines"]
    return f"example (from {CASE}/{kind}/{entries[0].name}):\n" + "".join(f"  {line}\n" for line in lines)
