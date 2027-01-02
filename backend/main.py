import logging
import time

from backend.output import write_output
from backend.server import start_http_server
from backend.service import get_all_trains
from backend.gtfs import load_gtfs

logger = logging.getLogger(__name__)

REFRESH_INTERVAL = 15


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)


def main():
    logger.info("VicRail Monitor starting...")
    server = start_http_server()
    logger.info("Local data server running at http://127.0.0.1:8765")
    gtfs_data = load_gtfs()

    try:
        while True:
            start_time = time.monotonic()

            try:
                result = get_all_trains()
                payload = write_output(result, gtfs_data)

                logger.info(
                    "Updated %d trains | Metro: %s | V/Line: %s",
                    payload["train_count"],
                    "Online" if result.metro_ok else "Offline",
                    "Online" if result.vline_ok else "Offline",
                )

                for operator, error in result.errors.items():
                    logger.error("%s feed: %s", operator, error)

            except Exception:
                logger.exception("Failed to update train data")

            elapsed = time.monotonic() - start_time
            sleep_time = max(0, REFRESH_INTERVAL - elapsed)

            time.sleep(sleep_time)

    except KeyboardInterrupt:
        logger.info("VicRail Monitor closing...")
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
