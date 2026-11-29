"""Background work queue abstraction.

* ``rq``     — Redis + RQ (production path; docker-compose runs a worker).
* ``inline`` — executes jobs immediately in-process using the *same container*
  as the API (tests and Redis-free local runs). Clearly labeled; not a
  production queue.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from app.core.config import Settings

if TYPE_CHECKING:
    from redis import Redis


class TaskQueue(Protocol):
    def enqueue_review(self, review_run_id: str) -> object: ...

    def enqueue_validation(self, validation_run_id: str) -> object: ...


class RQTaskQueue:
    """Redis-backed queue via RQ."""

    def __init__(self, settings: Settings, redis_client: Redis) -> None:
        from rq import Queue

        self.settings = settings
        self.review_queue: Queue = Queue(settings.review_queue_name, connection=redis_client)
        self.validation_queue: Queue = Queue(settings.validation_queue_name, connection=redis_client)

    def enqueue_review(self, review_run_id: str) -> object:
        from app.workers.jobs import run_review_job

        return self.review_queue.enqueue(
            run_review_job, review_run_id, job_timeout=self.settings.job_timeout_seconds
        )

    def enqueue_validation(self, validation_run_id: str) -> object:
        from app.workers.jobs import run_validation_job

        return self.validation_queue.enqueue(
            run_validation_job, validation_run_id, job_timeout=self.settings.job_timeout_seconds
        )


class InlineTaskQueue:
    """Executes jobs synchronously in-process bound to the owning container."""

    review_queue = None  # marker: no external Redis queue

    def __init__(self) -> None:
        self._container = None

    def bind(self, container) -> None:
        self._container = container

    def enqueue_review(self, review_run_id: str) -> object:
        from app.workers.jobs import execute_review

        container = self._container
        if container is None:  # pragma: no cover - defensive
            raise RuntimeError("InlineTaskQueue is not bound to a container.")
        execute_review(review_run_id, container)
        return {"inline": True, "job": "review", "id": review_run_id}

    def enqueue_validation(self, validation_run_id: str) -> object:
        from app.workers.jobs import execute_validation

        container = self._container
        if container is None:  # pragma: no cover - defensive
            raise RuntimeError("InlineTaskQueue is not bound to a container.")
        execute_validation(validation_run_id, container)
        return {"inline": True, "job": "validation", "id": validation_run_id}


def build_queue(settings: Settings) -> RQTaskQueue | InlineTaskQueue:
    if settings.queue_backend == "inline":
        return InlineTaskQueue()
    import redis as redis_lib
    from redis.exceptions import ConnectionError as RedisConnectionError

    client = redis_lib.Redis.from_url(settings.redis_url)
    try:
        client.ping()
    except RedisConnectionError as exc:
        raise RuntimeError(
            f"QUEUE_BACKEND=rq but Redis is unreachable at {settings.redis_url}. "
            "Start Redis (docker compose up -d redis) or set QUEUE_BACKEND=inline for "
            "Redis-free local runs/tests."
        ) from exc
    return RQTaskQueue(settings, client)
