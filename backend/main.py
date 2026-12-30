import logging
import time


from backend.service import get_all_trains
from backend.output import write_output


REFRESH_INTERVAL = 15




logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
        )



def main():
    logging.info("VicRail Monitor starting...")


    try:
        while True:
            start_time = time.monotonic()


            try:
                result = get_all_trains()
                payload = write_output(result)


                logging.info(
                        "Updated %d trains | Metro: %s | V/Line: %s",
                        payload["train_count"],
                        "Online" if result.metro_ok else "Offline",
                        "Online" if result.vline_ok else "Offline",
                        )


                for operatorm, error in result.errors.items():
                    loggin.error("%s feed: %s", operator, error)


            except Exception:
                logging.exception("Failed to update train data")



            elapsed = time.monotonic() - start_time
            sleep_time = max(0, REFRESH_INTERVAL - elapsed)


            time.sleep(sleep_time)


    except KeyboardInterrupt:
        logging.info("VicRail Monitor clossing...")



if __name__ == "__main__":
    main()
