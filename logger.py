from datetime import datetime

def log_run(message):

    with open("etl_log.txt", "a") as f:

        f.write(
            f"{datetime.now()} : {message}\n"
        )