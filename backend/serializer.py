from datetime import UTC, datetime


def build_payload(result):
    trains = []

    for train in result.trains:
        if not train.should_display:
            continue

        trains.append(
            {
                "vehicle_id": train.vehicle_id,
                "operator": train.operator,
                "trip_id": train.trip_id,
                "route_id": train.route_id,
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
