"""Optional Redis backend and Prometheus instrumentation."""

import os

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from redis import Redis
from redis.exceptions import RedisError

from app.queue import validate_name
from app.server import serve

REQUESTS = Counter("http_requests_total", "HTTP responses", ["method", "route", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP response time", ["method", "route"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
ERRORS = Counter("http_errors_total", "HTTP errors", ["method", "route", "status"])
DATABASE = Histogram("queue_db_operation_seconds", "Redis call time", ["operation"])
DEPTH = Gauge("queue_depth", "Current length of the shared queue")
DATABASE_UP = Gauge("queue_database_up", "Whether the app can query Redis")

QUEUE_KEY = "lab-queue:names"


class RedisQueue:
    def __init__(self, client):
        self.client = client

    def execute(self, operation, *args):
        try:
            with DATABASE.labels(operation).time():
                return getattr(self.client, operation)(QUEUE_KEY, *args)
        except RedisError as error:
            raise OSError("Redis unavailable") from error

    def join(self, _path, name):
        return self.execute("rpush", validate_name(name))

    def take(self, _path):
        name = self.execute("lpop")
        if name is None:
            raise LookupError("empty")
        return name

    def metrics(self):
        try:
            depth = self.execute("llen")
        except OSError:
            DATABASE_UP.set(0)
            DEPTH.set(float("nan"))
        else:
            DATABASE_UP.set(1)
            DEPTH.set(depth)
        return generate_latest(), CONTENT_TYPE_LATEST


def observe(method, path, status, elapsed):
    route = path if path in {"/health", "/join", "/next", "/metrics"} else "unknown"
    REQUESTS.labels(method, route, status).inc()
    LATENCY.labels(method, route).observe(elapsed)
    if status >= 400:
        ERRORS.labels(method, route, status).inc()


def main():
    client = Redis.from_url(
        os.environ["REDIS_URL"], decode_responses=True,
        socket_connect_timeout=1, socket_timeout=1, retry_on_timeout=False,
    )
    queue = RedisQueue(client)
    serve(
        "0.0.0.0", 8000, None,
        add=queue.join, remove=queue.take, metrics=queue.metrics, observe=observe,
    )


if __name__ == "__main__":
    main()
