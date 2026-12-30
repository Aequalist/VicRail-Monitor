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


        data[operator] = {
                "routes": {
                    route["route_id"]: route
                    for route in routes
                    },
                "trips": {
                    trip["trip_id"]: trip
                    for trip in trips
                    },
                }
    return data
