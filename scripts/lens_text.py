"""Render the text the lens skills share from its one source (D-B6, D-B34): `just lens-text` writes the copies, a test checks them."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
LENSES = ("adversary", "builder-agent-advocate", "experimental-scientist", "intent-engineer", "language-designer", "minimalist-architect")
FORMAT_SOURCE = SKILLS / "panel" / "panel-format.md"
AUTHORITY_SOURCE = SKILLS / "panel" / "lens-authority.md"
AUTHORITY_LENSES = tuple(lens for lens in LENSES if lens != "experimental-scientist")
START, END = "<!-- lens-block:start -->", "<!-- lens-block:end -->"
FORMAT_HEADER = "<!-- generated from skills/panel/panel-format.md by `just lens-text`; edit it there -->"
AUTHORITY_OPEN = "<!-- generated from skills/panel/lens-authority.md by `just lens-text`: -->"
AUTHORITY_CLOSE = "<!-- /generated -->"
FORMAT_SECTION = re.compile(r"^## Panel format\n.*?(?=^## |\Z)", re.DOTALL | re.MULTILINE)
AUTHORITY_SPAN = re.compile(re.escape(AUTHORITY_OPEN) + r".*?" + re.escape(AUTHORITY_CLOSE), re.DOTALL)


def format_block() -> str:
    text = FORMAT_SOURCE.read_text(encoding="utf-8")
    return text.split(START, 1)[1].split(END, 1)[0].strip()


def authority_text() -> str:
    return AUTHORITY_SOURCE.read_text(encoding="utf-8").strip()


def render(lens: str, text: str) -> str:
    """The lens SKILL.md text with each shared block in place."""
    section = f"## Panel format\n\n{FORMAT_HEADER}\n{format_block()}\n\n"
    text = FORMAT_SECTION.sub(lambda _: section, text, count=1)
    if lens in AUTHORITY_LENSES:
        span = f"{AUTHORITY_OPEN}{authority_text()}{AUTHORITY_CLOSE}"
        text = AUTHORITY_SPAN.sub(lambda _: span, text)
    return text


def stale() -> list[str]:
    """The lens skills whose SKILL.md differs from what the sources render."""
    out = []
    for lens in LENSES:
        path = SKILLS / lens / "SKILL.md"
        current = path.read_text(encoding="utf-8")
        if render(lens, current) != current:
            out.append(lens)
    return out


def main(argv: list[str] | None = None) -> int:
    check = "--check" in (sys.argv[1:] if argv is None else argv)
    names = stale()
    if check:
        sys.stdout.write(("stale lens text (run `just lens-text`): " + ", ".join(names) if names else "lens text is current") + "\n")
        return 1 if names else 0
    for lens in names:
        path = SKILLS / lens / "SKILL.md"
        path.write_text(render(lens, path.read_text(encoding="utf-8")), encoding="utf-8")
        sys.stdout.write(f"wrote {path.relative_to(ROOT)}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
