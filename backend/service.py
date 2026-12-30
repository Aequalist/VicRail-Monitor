from backend.feeds import fetch_metro, fetch_vline
from backend.decoder import decode_feed, extract_trains



def get_all_trains():
    trains = []


    # Metro
    metro_data = fetch_metro()
    metro_feed = decode_feed(metro_data)
    trains.extend(extract_trains(metro_feed, "metro"))


    # V/Line
    vline_data = fetch_vline()
    vline_feed = decode_feed(vline_data)
    trains.extend(extract_trains(vline_feed, "vline"))


    return trains
