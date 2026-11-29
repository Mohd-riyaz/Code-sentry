"""RQ worker entry point: `python -m app.workers.rq_worker`."""

from __future__ import annotations

import logging

import redis
from rq import Worker

from app.core.config import get_settings


def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)
    connection = redis.Redis.from_url(settings.redis_url)
    worker = Worker(
        [settings.review_queue_name, settings.validation_queue_name],
        connection=connection,
    )
    worker.work()


if __name__ == "__main__":
    main()
