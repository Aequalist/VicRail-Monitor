from datetime import UTC, datetime


def build_payload(result, gtfs_data):
    trains = []

    for train in result.trains:
        if not train.should_display:
            continue

        route = gtfs_data[train.operator]["routes"].get(train.route_id, {})
        colour = "#" + (route.get("route_color") or "888888")

        trip_stops = gtfs_data[train.operator]["trip_stops"].get(
                train.trip_id
        )

        if not trip_stops:
            suffix = "-".join(train.trip_id.split("-")[-2:])
            trip_stops = gtfs_data[train.operator][
                "trip_stops_by_route_suffix"
            ].get(train.route_id, {}).get(suffix, {})
                              
        
        origin = trip_stops.get("origin", "Unknown")
        destination = trip_stops.get("destination", "Unknown")

        trains.append(
            {
                "vehicle_id": train.vehicle_id,
                "operator": train.operator,
                "trip_id": train.trip_id,
                "route_id": train.route_id,
                "origin": origin,
                "destination": destination,
                "colour": colour,
                "latitude": train.latitude,
                "longitude": train.longitude,
                "bearing": train.bearing,
                "timestamp": train.timestamp,
                "age_seconds": round(train.age_seconds, 1),
                "status": "stale" if train.is_stale else "live",
            }
        )

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "feeds": {
            "metro": result.metro_ok,
            "vline": result.vline_ok,
        },
        "errors": result.errors,
        "train_count": len(trains),
        "trains": trains,
    }
