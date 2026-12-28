# Structured (JSON) logs with a request ID on every line.
# Standard library only: logging, json, sys and contextvars.
import json
import logging
import sys
from contextvars import ContextVar

# Holds the ID of the request being handled right now.
# Each request gets its own value, so lines from many requests
# stay apart, even when they run at the same time.
request_id_var = ContextVar("request_id", default="no-request")


class JsonFormatter(logging.Formatter):
    # Turns each log record into one line of JSON.
    def format(self, record):
        line = {
            "level": record.levelname,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        # Extra facts passed with extra={"fields": {...}}.
        line.update(getattr(record, "fields", {}))
        return json.dumps(line, sort_keys=True)


def get_logger():
    # Make the logger once. Calling this again gives the same one.
    logger = logging.getLogger("notes_app")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        # Do not also print through the root logger.
        logger.propagate = False
    return logger


if __name__ == "__main__":
    logger = get_logger()
    # The middleware normally sets this. We set it by hand here.
    request_id_var.set("demo-req-1")
    logger.info(
        "question received",
        extra={"fields": {"owner": "alice", "question_length": 12}},
    )
    logger.warning(
        "api key rejected",
        extra={"fields": {"reason": "unknown key"}},
    )
    print("The key itself is never written to the log.")
