"""Every tool is declared with verbs.read or verbs.write: no raw registration, no registry access (shelf's `verbs.lint`)."""

from verbs.lint import main


def test_no_raw_tool_registration_in_the_source() -> None:
    assert main(["src"]) == 0
