"""One version of everything in skills/: no two files there hold the same bytes (a shared fixture lives once, in evals/skills/fixtures)."""

from pathlib import Path

from content_digest import digest_bytes

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def test_no_two_files_under_skills_have_the_same_bytes():
    seen: dict[str, Path] = {}
    twins: list[str] = []
    paths = sorted(SKILLS.rglob("*"))
    assert [p for p in paths if p.is_symlink()] == [], "a symlink under skills/ hides a second copy"
    for path in paths:
        if not path.is_file() or "__pycache__" in path.parts or path.stat().st_size == 0:
            continue
        key = digest_bytes(path.read_bytes(), length=32)
        if key in seen:
            twins.append(f"{path.relative_to(SKILLS)} repeats {seen[key].relative_to(SKILLS)}")
        else:
            seen[key] = path
    assert len(seen) > 50, "the walk found too few files to mean anything"
    assert twins == [], "one version of everything: keep one copy and point the others at it:\n" + "\n".join(twins)
