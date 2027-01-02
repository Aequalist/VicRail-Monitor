from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

FONTS_DIR = (
    Path(__file__).resolve().parent.parent
    / "vendor"
    / "tileserver-gl"
    / "node_modules"
    / "tileserver-gl-styles"
    / "fonts"
)


class TrainDataHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        requested_path = path.split("?", 1)[0]

        if requested_path == "/trains.json" or requested_path.startswith("/geojson/"):
            self.directory = str(DATA_DIR)

        elif requested_path.startswith("/fonts/"):
            self.directory = str(FONTS_DIR)
            path = requested_path[len("/fonts") :]

        else:
            self.directory = str(FRONTEND_DIR)

        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format, *args):
        pass


def start_http_server():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    handler = partial(TrainDataHandler, directory=str(DATA_DIR))

    server = ThreadingHTTPServer(("127.0.0.1", 8765), handler)

    thread = Thread(target=server.serve_forever, daemon=True)

    thread.start()

    return server
