import json
import os
from pathlib import Path

from backend.serializer import build_payload

OUTPUT_PATH = Path("data/trains.json")


def write_output(result, gtfs_data):
    payload = build_payload(result, gtfs_data)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = OUTPUT_PATH.with_suffix(".tmp")

    with temporary_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)

    os.replace(temporary_path, OUTPUT_PATH)

    return payload
