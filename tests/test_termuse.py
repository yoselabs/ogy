"""Where a term is used is computed from the sentences (decision product/language/decision/term-sources, answered computed)."""

import json
lazy from pathlib import Path

from tests.v1_fixtures import ogy

from ogy import cli

MEMBER = {"address": "product/shared/term/member", "word": "member", "says": "A person who borrows tools."}
TOOL_SHED = {"address": "product/shared/term/tool-shed", "word": "tool shed", "says": "Where the tools wait."}


def test_impact_and_show_on_a_term_list_the_entries_that_say_its_word(repo: Path) -> None:
    """The matcher of the word limit: a plural counts, a backticked span is code, the term itself is no user."""
    lender = {"address": "product/app/actor/lender", "says": "Lends to `member` only.", "nature": "human", "src": ["code:app.py#lend"]}
    assert ogy(repo, "put", json.dumps([MEMBER, TOOL_SHED, lender]))[0] == cli.OK
    found = [line for line in ogy(repo, "impact", "product/shared/term/member")[1] if line.startswith("used by ")]
    assert "used by product/app/area/app" in found and "used by product/app/workflow/borrow/step/ask" in found  # "members"
    assert "used by product/app/actor/lender" not in found and "used by product/shared/term/member" not in found
    assert "used by product/app/area/app" in ogy(repo, "show", "product/shared/term/member")[1]


def test_a_term_no_sentence_says_is_work(repo: Path) -> None:
    """Rule product/language/rule/term-use-is-computed: a term no area uses."""
    ogy(repo, "put", json.dumps([MEMBER, TOOL_SHED]))
    unused = [line.split(" (")[0] for line in ogy(repo, "work")[1] if line.startswith("unused term: ")]
    assert unused == ["unused term: product/shared/term/tool-shed"]
