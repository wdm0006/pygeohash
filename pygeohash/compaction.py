"""Compact and expand sets of geohash cells.

A full set of 32 sibling cells is equivalent to their parent, so a region
covered at one precision can be stored with far fewer keys. Both functions are
pure Python and keep the base install dependency-free.
"""

from __future__ import annotations

from itertools import product
from typing import Collection, Dict, List, Optional, Set

from pygeohash.bounding_box import DEFAULT_MAX_CELLS, _validate_max_cells
from pygeohash.types import is_valid_geohash

__all__ = ["compact_geohashes", "expand_geohashes"]

_ALPHABET: str = "0123456789bcdefghjkmnpqrstuvwxyz"
_MAX_PRECISION: int = 12


def _normalize(geohashes: Collection[str]) -> Set[str]:
    if isinstance(geohashes, str):
        raise TypeError("geohashes must be a collection of geohash strings, not a single string; wrap it in a list")
    cells: Set[str] = set()
    for index, geohash in enumerate(geohashes):
        if not is_valid_geohash(geohash):
            raise ValueError(f"Invalid geohash {geohash!r} (at index {index})")
        cells.add(geohash.lower())
    return cells


def _drop_covered(cells: Set[str]) -> Set[str]:
    """Remove every cell that has a proper ancestor in ``cells``."""
    return {cell for cell in cells if not any(cell[:n] in cells for n in range(1, len(cell)))}


def compact_geohashes(geohashes: Collection[str]) -> List[str]:
    """Replace complete groups of 32 sibling cells with their parent.

    Input is lowercased, validated and deduplicated. Cells already covered by
    a shorter cell in the input are dropped, then complete sibling groups are
    merged repeatedly, so 32 x 32 cells at one precision reach the
    grandparent. Cells may have mixed precision. The covered area is unchanged.

    Args:
        geohashes (Collection[str]): Geohash cells, 1-12 characters each. A bare
            string is rejected.

    Returns:
        List[str]: Sorted unique cells covering exactly the same area.

    Raises:
        TypeError: If ``geohashes`` is a single string.
        ValueError: If any element is not a valid geohash.
    """
    cells = _drop_covered(_normalize(geohashes))
    by_length: Dict[int, Set[str]] = {}
    for cell in cells:
        by_length.setdefault(len(cell), set()).add(cell)

    for length in range(_MAX_PRECISION, 1, -1):
        level = by_length.get(length)
        if not level:
            continue
        counts: Dict[str, int] = {}
        for cell in level:
            parent = cell[:-1]
            counts[parent] = counts.get(parent, 0) + 1
        merged = {parent for parent, count in counts.items() if count == len(_ALPHABET)}
        if merged:
            level.difference_update([cell for cell in level if cell[:-1] in merged])
            by_length.setdefault(length - 1, set()).update(merged)

    return sorted(cell for level in by_length.values() for cell in level)


def expand_geohashes(
    geohashes: Collection[str], precision: int, *, max_cells: Optional[int] = DEFAULT_MAX_CELLS
) -> List[str]:
    """Expand cells to one uniform precision.

    Cells shorter than ``precision`` become all of their descendants at
    ``precision``; longer cells are replaced by their ancestor at
    ``precision``. This inverts :func:`compact_geohashes`: for any set ``S`` of
    precision-``p`` cells, ``set(expand_geohashes(compact_geohashes(S), p))``
    equals ``set(S)``.

    Args:
        geohashes (Collection[str]): Geohash cells, 1-12 characters each. A bare
            string is rejected.
        precision (int): Target precision, 1-12.
        max_cells (Optional[int]): Keyword-only upper bound on the number of
            returned cells (default 5,000,000), checked before any expansion.
            Pass ``None`` to disable the limit.

    Returns:
        List[str]: Sorted unique cells, all ``precision`` characters long.

    Raises:
        TypeError: If ``geohashes`` is a single string.
        ValueError: If an element, ``precision`` or ``max_cells`` is invalid, or
            the result would exceed ``max_cells``.
    """
    if isinstance(precision, bool) or not isinstance(precision, int):
        raise ValueError("Precision must be an integer")
    if not 1 <= precision <= _MAX_PRECISION:
        raise ValueError(f"Precision must be between 1 and {_MAX_PRECISION}")
    _validate_max_cells(max_cells)

    cells = _drop_covered({cell[:precision] for cell in _normalize(geohashes)})
    total = sum(len(_ALPHABET) ** (precision - len(cell)) for cell in cells)
    if max_cells is not None and total > max_cells:
        raise ValueError(
            f"Expansion would produce {total} cells at precision {precision}, which exceeds "
            f"max_cells={max_cells}. Lower the precision or pass max_cells=None to disable the limit."
        )

    result: List[str] = []
    for cell in cells:
        suffixes = product(_ALPHABET, repeat=precision - len(cell))
        result.extend(cell + "".join(suffix) for suffix in suffixes)
    result.sort()
    return result
