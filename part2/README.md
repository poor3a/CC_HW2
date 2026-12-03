# Lab queue

## Test without Docker

Run from `part2`:

```text
python -m pip install -r requirements-dev.txt
pytest
```

Preserve the
`__VERSION__` text in the source HTML.

## Run with Docker Compose

Copy `.env.example` to `.env` and set `APP_PORT=8081`.
Run all commands below from `part2`. Open the Postman collection and set
`baseUrl` to `http://localhost:8081`.

```powershell
docker compose -p hw2-single -f compose.single.yaml up -d --build
docker compose -p hw2-single -f compose.single.yaml down
docker compose -p hw2-fixed up -d --build --scale app=3
python tools/concurrent_join.py --url http://127.0.0.1:8081 --drain
python tools/concurrent_join.py --url http://127.0.0.1:8081
python tools/concurrent_next.py --url http://127.0.0.1:8081
docker compose -p hw2-fixed logs proxy
docker compose -p hw2-fixed down
```

For the unlocked baseline, use a distinct project and an empty volume.

```powershell
docker compose -p hw2-before -f compose.yaml -f compose.before.yaml up -d --build --scale app=3
python tools/concurrent_join.py --url http://127.0.0.1:8081 --drain
docker compose -p hw2-before logs proxy
docker compose -p hw2-before -f compose.yaml -f compose.before.yaml down
```

The baseline mount replaces only the queue module. The 20 ms pause makes a
competing read observable. A nonzero script exit signals a reproduced race.

## Redis and monitoring

Redis uses a private Compose network and stores an AOF in its named volume.

```powershell
docker compose -p hw2-redis -f compose.redis.yaml up -d --build --scale app=3
docker compose -p hw2-redis -f compose.redis.yaml down
docker compose -p hw2-redis -f compose.redis.yaml -f compose.monitor.yaml up -d --build --scale app=3
```

Prometheus is available at `http://localhost:9090`. Use a separate port or
stop the previous project before starting another one on the same host port.
