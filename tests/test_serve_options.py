"""`options_of` refuses what the old constructor refused: an unknown key and a wrong type."""

import pytest
from pydantic import ValidationError

from ogy.serve_options import ServeOptions, options_of


def test_options_of_builds_the_options() -> None:
    assert options_of({"port": 80}) == ServeOptions(port=80)


@pytest.mark.parametrize("kwargs", [{"nope": 1}, {"port": "80"}, {"port": True}])
def test_options_of_refuses_unknown_keys_and_wrong_types(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        options_of(kwargs)
