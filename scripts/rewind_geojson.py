"""Rewind GeoJSON polygons so exterior rings run clockwise, as d3-geo (and therefore Plotly geo maps) expects.

RFC 7946 GeoJSON uses counter-clockwise exterior rings; d3 interprets those as "the whole globe except this shape",
which renders as a filled rectangle. Run after any boundary rebuild:

    python scripts/rewind_geojson.py data/processed/geo/states.geojson data/processed/geo/lgas.geojson
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient


def rewind(geom: dict) -> dict:
    g = shape(geom)
    if g.geom_type == "Polygon":
        g = orient(g, sign=-1.0)
    elif g.geom_type == "MultiPolygon":
        g = type(g)([orient(p, sign=-1.0) for p in g.geoms])
    return mapping(g)


def main(paths: list[str]) -> None:
    for p in map(Path, paths):
        fc = json.loads(p.read_text())
        for f in fc["features"]:
            f["geometry"] = rewind(f["geometry"])
        p.write_text(json.dumps(fc, separators=(",", ":")))
        print(f"rewound {p} ({len(fc['features'])} features, {p.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main(sys.argv[1:])
