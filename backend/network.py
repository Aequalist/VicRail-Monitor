import csv
import pickle
from pathlib import Path
from time import perf_counter

from pyproj import Transformer
from shapely.geometry import LineString

SIMPLIFY_TOLERANCES = (80.0, 20.0, 2.0)

ROOT = Path(__file__).resolve().parent.parent
GTFS_DIR = ROOT / "data" / "gtfs"
CACHE_DIR = ROOT / "data" / "cache"

TRANSFORMER = Transformer.from_crs(
    "EPSG:4326",
    "EPSG:3857",
    always_xy=True,
)

INVERSE_TRANSFORMER = Transformer.from_crs(
    "EPSG:3857",
    "EPSG:4326",
    always_xy=True,
)


def get_colour(route):
    return "#" + route.get("route_color", "888888")


def get_cache_path(operator):
    return CACHE_DIR / f"{operator}_shapes.pkl"


def load_network_geometry(data):
    network = {}

    for operator in ("vline", "metro"):
        print(f"Loading {operator} geometry...")

        path = GTFS_DIR / operator / "shapes.txt"
        cache_path = get_cache_path(operator)

        source_files = [
            path,
            GTFS_DIR / operator / "routes.txt",
            GTFS_DIR / operator / "trips.txt",
        ]

        source_signature = [
            ("EPSG:3857", 3, SIMPLIFY_TOLERANCES),
            *((file.stat().st_mtime_ns, file.stat().st_size) for file in source_files),
        ]

        start = perf_counter()

        if cache_path.exists():
            with cache_path.open("rb") as file:
                cached = pickle.load(file)

            if cached["signature"] == source_signature:
                colour_segments = cached["colour_segments"]
                print(f"{operator}: loaded geometry from cache")
            else:
                colour_segments = None
        else:
            colour_segments = None

        print(f"{operator}: cache loading {perf_counter() - start:.2f}s")

        if colour_segments is None:
            print(f"{operator}: bui;ding geometry cache...")

            shape_routes = {}

            for trip in data[operator]["trips"].values():
                shape_id = trip["shape_id"]
                route_id = trip["route_id"]

                if shape_id:
                    shape_routes.setdefault(shape_id, set()).add(route_id)

            colour_segments = {tolerance: {} for tolerance in SIMPLIFY_TOLERANCES}

            def save_shape(
                shape_id,
                coordinates,
                shape_routes=shape_routes,
                operator=operator,
                colour_segments=colour_segments,
            ):
                if len(coordinates) < 2:
                    return

                route_ids = shape_routes.get(shape_id, set())
                used_colours = set()

                for route_id in route_ids:
                    route = data[operator]["routes"].get(route_id)

                    if not route:
                        continue

                    if route.get("route_short_name") == "Replacement Bus":
                        continue

                    colour = get_colour(route)

                    if colour in used_colours:
                        continue

                    used_colours.add(colour)

                    for tolerance in SIMPLIFY_TOLERANCES:
                        line = LineString(coordinates).simplify(
                            tolerance,
                            preserve_topology=False,
                        )

                        simplified = list(line.coords)

                        if len(simplified) < 2:
                            continue

                        colour_segments[tolerance].setdefault(colour, []).append(
                            simplified
                        )

            with path.open(encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)

                current_shape = None
                points = []

                for row in reader:
                    shape_id = row["shape_id"]

                    if shape_id != current_shape:
                        if current_shape is not None:
                            save_shape(current_shape, points)

                        current_shape = shape_id
                        points = []

                    longitude = float(row["shape_pt_lon"])
                    latitude = float(row["shape_pt_lat"])
                    x, y = TRANSFORMER.transform(longitude, latitude)
                    points.append((x, y))

                if current_shape is not None:
                    save_shape(current_shape, points)

            CACHE_DIR.mkdir(parents=True, exist_ok=True)

            with cache_path.open("wb") as file:
                pickle.dump(
                    {"signature": source_signature, "colour_segments": colour_segments},
                    file,
                    protocol=pickle.HIGHEST_PROTOCOL,
                )

            print(f"{operator}: cache created")
            print(f"{operator}: geometry ready in {perf_counter() - start:.2f}s")

        network[operator] = colour_segments

    return network


def export_network_geojson(network):
    geojson = {}

    for operator, colour_segments in network.items():
        geojson[operator] = {}

        for tolerance, colour_groups in colour_segments.items():
            features = []

            for colour, segments in colour_groups.items():
                for segment in segments:
                    coordinates = [
                        list(INVERSE_TRANSFORMER.transform(x, y)) for x, y in segment
                    ]

                    features.append(
                        {
                            "type": "Feature",
                            "properties": {
                                "operator": operator,
                                "colour": colour,
                                "tolerance": tolerance,
                            },
                            "geometry": {
                                "type": "LineString",
                                "coordinates": coordinates,
                            },
                        }
                    )

            geojson[operator][tolerance] = {
                "type": "FeatureCollection",
                "features": features,
            }

    return geojson
