"""Field declarations shared by v3 schema guards, without importing v1."""

from ogy.v3.schema import COMMON, KINDS, SHAPES


def fields_of(shape: str) -> dict[str, str]:
    """Return an independent field map, including common fields for entry kinds."""
    return {**COMMON, **SHAPES[shape]} if shape in KINDS else dict(SHAPES[shape])
