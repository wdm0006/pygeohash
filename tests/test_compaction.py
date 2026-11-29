import random

import pytest

import pygeohash as pgh
from pygeohash import compaction

ALPHABET = "0123456789bcdefghjkmnpqrstuvwxyz"
BOXES = [
    pgh.BoundingBox(57.0, 10.0, 58.0, 11.0),
    pgh.BoundingBox(-0.5, -0.5, 0.5, 0.5),
    pgh.BoundingBox(40.0, -75.0, 41.0, -73.5),
]


def children(parent):
    return [parent + c for c in ALPHABET]


@pytest.mark.parametrize("box", BOXES)
@pytest.mark.parametrize("precision", [3, 4, 5])
def test_round_trip_on_box_coverage(box, precision):
    cells = pgh.geohashes_in_box(box, precision)
    compact = pgh.compact_geohashes(cells)
    assert pgh.expand_geohashes(compact, precision) == sorted(cells)
    assert len(compact) <= len(cells)


@pytest.mark.parametrize("seed", range(8))
def test_round_trip_on_seeded_random_sets(seed):
    rng = random.Random(seed)  # noqa: S311
    precision = 4
    parents = ["".join(rng.choices(ALPHABET, k=2)) for _ in range(3)]
    cells = set()
    for parent in parents:
        for mid in children(parent):
            cells.update(rng.sample(children(mid), rng.choice([32, 32, 31, 5])))
    cells.update("".join(rng.choices(ALPHABET, k=precision)) for _ in range(50))
    assert set(pgh.expand_geohashes(pgh.compact_geohashes(cells), precision)) == cells


def test_full_siblings_merge_and_31_do_not():
    assert pgh.compact_geohashes(children("u4pru")) == ["u4pru"]
    thirty_one = children("u4pru")[:-1]
    assert pgh.compact_geohashes(thirty_one) == sorted(thirty_one)


def test_cascading_merge_reaches_grandparent():
    grandchildren = [c for mid in children("u4p") for c in children(mid)]
    assert len(grandchildren) == 1024
    assert pgh.compact_geohashes(grandchildren) == ["u4p"]


def test_merge_can_reach_precision_one():
    assert pgh.compact_geohashes(children("u")) == ["u"]


def test_mixed_precision_and_redundant_input():
    mixed = children("u4pru") + ["u4pruy", "U4PRUYD", "ezs42", "ezs42"]
    assert pgh.compact_geohashes(mixed) == ["ezs42", "u4pru"]


def test_ancestor_dedup_without_merge():
    assert pgh.compact_geohashes(["u4pru", "u4pruy", "u4pruyd"]) == ["u4pru"]


def test_merged_parent_absorbs_after_dedup():
    cells = children("u4pru")[:-1] + ["u4pru" + ALPHABET[-1] + "0"]
    assert pgh.compact_geohashes(cells) == sorted(children("u4pru")[:-1] + ["u4pruz0"])
    full = children("u4pru") + ["u4pruz0"]
    assert pgh.compact_geohashes(full) == ["u4pru"]


def test_empty_and_sorted():
    assert pgh.compact_geohashes([]) == []
    assert pgh.expand_geohashes([], 3) == []
    out = pgh.compact_geohashes(["u4pruy", "ezs42", "9q8yy"])
    assert out == sorted(out)


@pytest.mark.parametrize("bad", ["u4pru!", "", "a", "u" * 13, 5, None])
def test_invalid_geohash_raises(bad):
    with pytest.raises(ValueError):
        pgh.compact_geohashes(["u4pru", bad])
    with pytest.raises(ValueError):
        pgh.expand_geohashes([bad], 5)


def test_bare_string_raises():
    with pytest.raises(TypeError):
        pgh.compact_geohashes("u4pru")
    with pytest.raises(TypeError):
        pgh.expand_geohashes("u4pru", 6)


def test_expand_shorter_and_longer():
    assert pgh.expand_geohashes(["u4"], 3) == children("u4")
    assert pgh.expand_geohashes(["u4pruyd", "u4pruyf"], 5) == ["u4pru"]
    assert pgh.expand_geohashes(["u4", "u4pru"], 3) == children("u4")


@pytest.mark.parametrize("precision", [0, 13, True, 5.0, "5"])
def test_expand_invalid_precision(precision):
    with pytest.raises(ValueError):
        pgh.expand_geohashes(["u4"], precision)


def test_expand_cap():
    with pytest.raises(ValueError, match="max_cells"):
        pgh.expand_geohashes(["u"], 12)
    with pytest.raises(ValueError):
        pgh.expand_geohashes(["u4"], 3, max_cells=31)
    assert len(pgh.expand_geohashes(["u4"], 3, max_cells=32)) == 32
    assert len(pgh.expand_geohashes(["u4"], 3, max_cells=None)) == 32
    for bad in (0, True, 1.5):
        with pytest.raises(ValueError):
            pgh.expand_geohashes(["u4"], 3, max_cells=bad)


def test_exported_lazily():
    assert pgh.compact_geohashes is compaction.compact_geohashes
    assert pgh.expand_geohashes is compaction.expand_geohashes
