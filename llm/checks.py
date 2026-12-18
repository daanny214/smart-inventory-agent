"""Language models write well but can change a number. Before any AI text reaches the owner or
a supplier, every number in it must come from the facts it was given."""

import re
from collections.abc import Iterable

_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _normal(token: str) -> str:
    token = token.replace(",", "")
    if "." in token:
        token = token.rstrip("0").rstrip(".")
    return token


def numbers_in(text: str) -> set[str]:
    """Every number written in the text, without thousands separators: "₦1,250.00" → "1250"."""
    return {_normal(match) for match in _NUMBER.findall(text)}


def unexpected_numbers(text: str, facts: Iterable[object]) -> set[str]:
    """Numbers in `text` that don't appear anywhere in `facts`."""
    allowed: set[str] = set()
    for fact in facts:
        allowed |= numbers_in(str(fact))
    return numbers_in(text) - allowed
