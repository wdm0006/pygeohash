"""Static signature fixture for geohash set compaction."""

from typing import List

import pygeohash as pgh

compact: List[str] = pgh.compact_geohashes(["u4pru", "u4prv"])
expanded: List[str] = pgh.expand_geohashes(compact, 5)
uncapped: List[str] = pgh.expand_geohashes(compact, 6, max_cells=None)
