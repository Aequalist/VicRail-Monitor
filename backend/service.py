from dataclasses import dataclass, field

import requests
from google.protobuf.message import DecodeError


from backend.feeds import fetch_metro, fetch_vline
from backend.decoder import decode_feed, extract_trains
from backend.models import Train



@dataclass
class ServiceResult:
    trains: list[Train] = field(default_factory=list)
    metro_ok: bool = False
    vline_ok: bool = False
    errors: dict[str, str] = field(default_factory=dict)


def get_all_trains() -> ServiceResult:
    result = ServiceResult()


    feeds = {
        "metro": fetch_metro,
        "vline": fetch_vline,
        }

    for operator, fetch in feeds.items():
        try:
            data = fetch()
            feed = decode_feed(data)
            trains = extract_trains(feed, operator)

            
            result.trains.extend(trains)


            if operator == "metro":
                result.metro_ok = True

            else:
                result.vline_ok = True


        except (requests.RequestException, DecodeError) as error:
            result.errors[operator] = str(error)


    return result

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
