import csv
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "gtfs"


def load_csv(operator, filename):
    path = DATA_DIR / operator / filename

    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_gtfs():
    data = {}

    for operator in ("metro", "vline"):
        routes = load_csv(operator, "routes.txt")
        trips = load_csv(operator, "trips.txt")
        stop_times = load_csv(operator, "stop_times.txt")
        stops = load_csv(operator, "stops.txt")

        stop_names = {
            stop["stop_id"]: stop["stop_name"]
            for stop in stops
        }

        trip_stops = {}

        for stop_time in stop_times:
            trip_id = stop_time["trip_id"]
            sequence = int(stop_time["stop_sequence"])
            stop_name = stop_names.get(stop_time["stop_id"])

            if not stop_name:
                continue

            if trip_id not in trip_stops:
                trip_stops[trip_id] = {
                        "first_sequence": sequence,
                        "last_sequence": sequence,
                        "origin": stop_name,
                        "destination": stop_name,
                }
                continue

            trip = trip_stops[trip_id]

            if sequence < trip["first_sequence"]:
                trip["first_sequence"] = sequence
                trip["origin"] = stop_name

            if sequence > trip["last_sequence"]:
                trip["last_sequence"] = sequence
                trip["destination"] = stop_name

        trip_stop_variants = {}

        for gtfs_trip in trips:
            trip_id = gtfs_trip["trip_id"]
            stop_info = trip_stops.get(trip_id)

            if not stop_info:
                continue
                
            suffix = "-".join(trip_id.split("-")[-2:])
            key = (gtfs_trip["route_id"], suffix)

            trip_stop_variants.setdefault(key, set()).add((
                stop_info["origin"],
                stop_info["destination"]
            ))

        trip_stops_by_route_suffix = {}

        for (route_id, suffix), variants in trip_stop_variants.items():
            if len(variants) != 1:
                continue

            origin, destination = next(iter(variants))

            trip_stops_by_route_suffix.setdefault(
                route_id, {}
            )[suffix] = {
                "origin": origin,
                "destination": destination
            }

        data[operator] = {
            "routes": {route["route_id"]: route for route in routes},
            "trips": {trip["trip_id"]: trip for trip in trips},
            "trip_stops_by_route_suffix": trip_stops_by_route_suffix,
            "trip_stops": {
                trip_id: {
                    "origin": trip["origin"],
                    "destination": trip["destination"],
                }
                for trip_id, trip in trip_stops.items()
            },
        }
    return data
