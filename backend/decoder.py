from google.transit import gtfs_realtime_pb2



def decode_feed(data: bytes):
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(data)

    return feed
