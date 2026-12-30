import math
from backend.models import Train
from google.transit import gtfs_realtime_pb2




def decode_feed(data: bytes):
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(data)

    return feed



def extract_trains(feed, operator: str) -> list[Train]:
    trains = []


    for entity in feed.entity:
        if not entity.HasField("vehicle"):
            continue
        

        vehicle = entity.vehicle


        # Checkl position exists
        if not vehicle.HasField("position"):
            continue


        position = vehicle.position


        # Check both co-ords exist
        if not position.HasField("latitude"):
            continue


        if not position.HasField("longitude"):
            continue


        latitude = position.latitude
        longitude = position.longitude


        # Validate co-ords ranges and reject invalid
        if not math.isfinite(latitude) or not math.isfinite(longitude):
            continue


        if not (-90 <= latitude <= 90):
            continue


        if not (-180 <= longitude <= 180):
            continue


        # Normalise bearing
        bearing = None


        if position.HasField("bearing"):
            bearing = position.bearing % 360


        # timestamp if available
        timestamp = None


        if vehicle.HasField("timestamp"):
            timestamp = vehicle.timestamp


        train = Train(
                vehicle_id=vehicle.vehicle.id,
                trip_id=vehicle.trip.trip_id or None,
                route_id=vehicle.trip.route_id or None,
                latitude=vehicle.position.latitude,
                longitude=vehicle.position.longitude,
                bearing=vehicle.position.bearing,
                timestamp=vehicle.timestamp or None,
                operator=operator
                )

        trains.append(train)

    return trains
