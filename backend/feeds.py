import os

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_KEY")


METRO_URL = "https://api.opendata.transport.vic.gov.au/opendata/public-transport/gtfs/realtime/v1/metro/vehicle-positions"

VLINE_URL = "https://api.opendata.transport.vic.gov.au/opendata/public-transport/gtfs/realtime/v1/vline/vehicle-positions"


def fetch_metro():
    headers = {"KeyID": API_KEY}

    response = requests.get(METRO_URL, headers=headers, timeout=15)
    print("Metro response headers:")
    print(dict(response.headers))
    response.raise_for_status()
    print("Metro HTTP:", response.status_code)
    print("Metro content type:", response.headers.get("Content-Type"))
    print("Metro raw response:", repr(response.content))
    return response.content


def fetch_vline():
    headers = {"KeyID": API_KEY}

    response = requests.get(VLINE_URL, headers=headers, timeout=15)
    response.raise_for_status()

    return response.content


if __name__ == "__main__":
    for name, fetch in [("Metro", fetch_metro), ("V/Line", fetch_vline)]:
        try:
            data = fetch()
            print(f"{name}: received {len(data)} bytes")
        except requests.RequestException as error:
            print(f"{name}: request failed: {error}")
