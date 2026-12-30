from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread


DATA_DIR = Path(__file__).resolve().parent.parent / "data"




class TrainDataHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/trains.json":
            self.send_error(404)
            return


        super().do_GET()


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
