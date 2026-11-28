"""pygeohash: A Python module for geohash encoding and operations.

This module provides functionality for encoding and decoding geohashes,
calculating distances between geohashes, finding adjacent geohashes,
and performing statistical operations on collections of geohashes.

The module uses a high-performance C implementation for core geohash operations.

Attributes:
    __author__ (str): The author of the module.
    __all__ (list): List of public functions and classes exported by the module.
"""

from importlib import import_module
from typing import TYPE_CHECKING, Dict, List

from pygeohash.geohash import decode, decode_exactly, decode_many, encode, encode_many, encode_strictly
from pygeohash.geohash_types import ExactLatLong, GeohashPrecision, LatLong
from pygeohash.logging import (
    add_file_handler,
    add_stream_handler,
    get_logger,
    logger,
    remove_all_handlers,
    set_log_level,
)

if TYPE_CHECKING:
    from pygeohash.bounding_box import (
        BoundingBox,
        do_boxes_intersect,
        geohashes_in_box,
        geohashes_in_radius,
        get_bounding_box,
        is_point_in_box,
        is_point_in_geohash,
    )
    from pygeohash.compaction import compact_geohashes, expand_geohashes
    from pygeohash.distances import geohash_approximate_distance, geohash_haversine_distance
    from pygeohash.neighbor import get_adjacent, get_neighbors
    from pygeohash.stats import eastern, mean, northern, southern, std, variance, western
    from pygeohash.types import (
        EARTH_RADIUS,
        PRECISION_TO_ERROR,
        Direction,
        Geohash,
        GeohashArray,
        GeohashCollection,
        GeohashDataFrame,
        GeohashList,
        GeohashSeries,
        Latitude,
        LatitudeArray,
        LatitudeSeries,
        Longitude,
        LongitudeArray,
        LongitudeSeries,
        assert_valid_geohash,
        assert_valid_latitude,
        assert_valid_longitude,
        is_valid_geohash,
        is_valid_latitude,
        is_valid_longitude,
    )
    from pygeohash.viz import folium_map, plot_geohash, plot_geohashes
    from pygeohash.interop import (
        Tile,
        geohash_from_int,
        geohash_to_int,
        geohash_to_quadkey,
        geohash_to_tile,
        quadkey_to_geohash,
        tile_to_geohash,
    )

__author__ = "willmcginnis"

__all__ = [
    # Core functions
    "encode",
    "encode_strictly",
    "decode",
    "decode_exactly",
    "encode_many",
    "decode_many",
    # Distance calculations
    "geohash_approximate_distance",
    "geohash_haversine_distance",
    # Types
    "LatLong",
    "ExactLatLong",
    "BoundingBox",
    "Direction",
    "GeohashPrecision",
    "GeohashCollection",
    "GeohashList",
    "Geohash",
    "Latitude",
    "Longitude",
    "LatitudeArray",
    "LongitudeArray",
    "GeohashArray",
    "GeohashSeries",
    "LatitudeSeries",
    "LongitudeSeries",
    "GeohashDataFrame",
    # Constants
    "EARTH_RADIUS",
    "PRECISION_TO_ERROR",
    # Bounding box operations
    "get_bounding_box",
    "is_point_in_box",
    "is_point_in_geohash",
    "do_boxes_intersect",
    "geohashes_in_box",
    "geohashes_in_radius",
    "compact_geohashes",
    "expand_geohashes",
    # Statistical operations
    "mean",
    "northern",
    "southern",
    "eastern",
    "western",
    "variance",
    "std",
    # Neighbor operations
    "get_adjacent",
    "get_neighbors",
    # Validation functions
    "assert_valid_geohash",
    "assert_valid_latitude",
    "assert_valid_longitude",
    "is_valid_geohash",
    "is_valid_latitude",
    "is_valid_longitude",
    # Logging functions
    "logger",
    "get_logger",
    "set_log_level",
    "add_stream_handler",
    "add_file_handler",
    "remove_all_handlers",
    # Visualization functions
    "plot_geohash",
    "plot_geohashes",
    "folium_map",
    # Grid interop (tiles, quadkeys, integer form)
    "Tile",
    "geohash_to_quadkey",
    "quadkey_to_geohash",
    "geohash_to_tile",
    "tile_to_geohash",
    "geohash_to_int",
    "geohash_from_int",
]

_LAZY_IMPORTS: Dict[str, str] = {
    name: module
    for module, names in (
        (
            "pygeohash.bounding_box",
            (
                "BoundingBox",
                "do_boxes_intersect",
                "geohashes_in_box",
                "geohashes_in_radius",
                "get_bounding_box",
                "is_point_in_box",
                "is_point_in_geohash",
            ),
        ),
        ("pygeohash.compaction", ("compact_geohashes", "expand_geohashes")),
        ("pygeohash.distances", ("geohash_approximate_distance", "geohash_haversine_distance")),
        (
            "pygeohash.interop",
            (
                "Tile",
                "geohash_from_int",
                "geohash_to_int",
                "geohash_to_quadkey",
                "geohash_to_tile",
                "quadkey_to_geohash",
                "tile_to_geohash",
            ),
        ),
        ("pygeohash.neighbor", ("get_adjacent", "get_neighbors")),
        ("pygeohash.stats", ("eastern", "mean", "northern", "southern", "std", "variance", "western")),
        (
            "pygeohash.types",
            (
                "EARTH_RADIUS",
                "PRECISION_TO_ERROR",
                "Direction",
                "Geohash",
                "GeohashArray",
                "GeohashCollection",
                "GeohashDataFrame",
                "GeohashList",
                "GeohashSeries",
                "Latitude",
                "LatitudeArray",
                "LatitudeSeries",
                "Longitude",
                "LongitudeArray",
                "LongitudeSeries",
                "assert_valid_geohash",
                "assert_valid_latitude",
                "assert_valid_longitude",
                "is_valid_geohash",
                "is_valid_latitude",
                "is_valid_longitude",
            ),
        ),
        ("pygeohash.viz", ("folium_map", "plot_geohash", "plot_geohashes")),
    )
    for name in names
}


def __getattr__(name: str) -> object:
    module = _LAZY_IMPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value: object = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> List[str]:
    return sorted(set(globals()) | set(__all__))
