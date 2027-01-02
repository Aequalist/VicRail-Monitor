import gzip
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent.parent
MBTILES = ROOT / "data" / "maps" / "victoria.mbtiles"

HOST = "127.0.0.1"
PORT = 8766


def get_metadata():
    with sqlite3.connect(MBTILES) as db:
        metadata = dict(db.execute("SELECT name, value FROM metadata"))

    return metadata


class TileHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/metadata.json":
            self.send_metadata()
            return

        if path.startswith("/tiles/") and path.endswith(".pbf"):
            self.send_tile(path)
            return

        self.send_error(404, "Not found")

    def send_metadata(self):
        metadata = get_metadata()

        response = {
            "tilejson": "3.0.0",
            "name": metadata["name"],
            "format": "pbf",
            "bounds": [float(x) for x in metadata["bounds"].split(",")],
            "center": [float(x) for x in metadata["center"].split(",")],
            "minzoom": int(metadata["minzoom"]),
            "maxzoom": int(metadata["maxzoom"]),
            "tiles": [
                f"http://{HOST}:{PORT}/tiles/{{z}}/{{x}}/{{y}}.pbf"
            ],
            "vector_layers": json.loads(metadata["json"])["vector_layers"],
        }

        body = json.dumps(response).encode()

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_tile(self, path):
        try:
            _, z, x, y = path.strip("/").split("/")
            z = int(z)
            x = int(x)
            y = int(y.removesuffix(".pbf"))

            if z < 0 or z > 14:
                raise ValueError

            tile_count = 1 << z

            if not (0 <= x < tile_count and 0 <= y < tile_count):
                raise ValueError

        except ValueError:
            self.send_error(400, "Invalid tile coordinates")
            return

        tms_y = (1 << z) - 1 - y

        with sqlite3.connect(MBTILES) as db:
            row = db.execute(
                    """
                    SELECT d.tile_data
                    FROM tiles_shallow s
                    JOIN tiles_data d USING(tile_data_id)
                    WHERE s.zoom_level = ?
                        AND s.tile_column = ?
                        AND s.tile_row = ?
                    """,
                    (z, x, tms_y),
                    ).fetchone()

            if row is None:
                self.send_error(404, "Tile not found")
                return

            body = row[0]

            self.send_response(200)
            self.send_header("Content-Type", "application/x-protobuf")
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            print(f"[TileServer] {format % args}")


def main():
    if not MBTILES.exists():
        raise FileNotFoundError(MBTILES)

    server = ThreadingHTTPServer((HOST, PORT), TileHandler)

    print(f"Serving Victoria tiles at http://{HOST}:{PORT}")
    server.serve_forever()

if __name__ == "__main__":
    main()
