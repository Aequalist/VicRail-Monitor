from backend.feeds import fetch_metro
from backend.decoder import decode_feed
from google.protobuf.json_format import MessageToDict



data = fetch_metro()
feed = decode_feed(data)


print(f"Entities received: {len(feed.entity)}")
print(f"Feed timestamp: {feed.header.timestamp}")


for entity in feed.entity[:5]:
    if entity.HasField("vehicle"):
        vehicle = entity.vehicle

        
        print(MessageToDict(vehicle, preserving_proto_field_name=True))
        break

        print("\nVehicle:")
        print(f" ID: {vehicle.vehicle.id}")
        print(f" Trip ID: {vehicle.trip.trip_id}")
        print(f" Route IDL {vehicle.trip.route_id}")
        print(f" Latitude: {vehicle.position.latitude}")
        print(f" Longitude: {vehicle.position.longitude}")
        print(f" Bearing: {vehicle.position.bearing}")
        print(f" Speed: {vehicle.position.speed}")
        print(f" Timestamp: {vehicle.timestamp}")
