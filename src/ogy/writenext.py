"""The entry to write next, by kind: what a written entry's work item (`ogy.nextwork`) needs, said as the entry to write and
the neighbour to cite. Read from the `requires` lines of the kind file whose `status` the item carries; no second list of steps.

Built here: decision product/inspection/decision/next-step-after-entry.
"""

lazy from ogy.kinds import Requirement
lazy from ogy.ontology import Ontology
lazy from ogy.receipts import Work

BACK = "<-"  # a path step that follows a link backwards: the entry to write holds the link


def _need(ontology: Ontology, item: Work) -> Requirement | None:
    """The `work` requirement of the item's kind that names the item's status (one with kinds to name)."""
    kind = ontology.get(item.address.split("/")[-2]) if item.address.count("/") >= 3 else None
    needs = kind.requires if kind is not None else ()
    return next((need for need in needs if need.work and need.status == item.status and need.kinds), None)


def line(ontology: Ontology, item: Work) -> str | None:
    """`  next write: ...` for a work item that a requirement of its kind owes, or None."""
    need = _need(ontology, item)
    if need is None:
        return None
    path = need.path or need.or_paths[0]
    names = " or ".join(need.kinds)
    step = path[0]
    if "*" in step:
        return None  # any link at all: no one entry to name
    if step.startswith(BACK):
        return f"  next write: a {names} with {step.removeprefix(BACK)} {item.address}"
    return f"  next write: a {names} named in {step} of {item.address}"


def lines(ontology: Ontology, items: list[Work]) -> list[str]:
    """One line per kind of need on the written entries, in the order of the work."""
    found = [text for item in items if (text := line(ontology, item)) is not None]
    return list(dict.fromkeys(found))
