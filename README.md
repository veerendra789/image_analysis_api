# Image Analysis API

Asynchronous image analysis service built with FastAPI, Redis, and RQ. Images are submitted via HTTP, processed in the background by a worker, and results are cached in Redis for fast subsequent lookups.

This project is structured for clarity, testability, and containerized deployment. It includes:
- A FastAPI application with typed request/response models
- Redis-backed caching, rate limiting, and job status tracking
- RQ-based background worker for image processing
- Optional ML model for local development (heuristic fallback in containers)
- Comprehensive tests and Docker/Compose configuration

## Project Structure

Key paths:

- `app/` – FastAPI application code (routers, services, configuration)
- `app/api/` – API route definitions (health, analyze image, status)
- `app/services/` – Business logic (image loading, hashing, model, cache, rate limiter, jobs)
- `app/workers/` – RQ tasks and worker entrypoint
- `app/core/` – Settings, exceptions, logging/middleware wiring
- `tests/` – Unit and integration tests
- `docker/` – Dockerfile and docker-compose configuration
- `scripts/` – Helper scripts (start API, start worker, run tests)
- `docs/` – Additional documentation (architecture, examples, testing, screenshots)

See the files in `docs/` for more detailed explanations:
- `docs/architecture.md` – Component-level architecture and data flows
- `docs/api-examples.md` – Endpoint examples and sample payloads
- `docs/testing.md` – How to run and interpret tests

## Requirements

- Python 3.9+
- Redis (for non-Docker local testing, or use Docker Compose)
- (Optional) PyTorch + torchvision installed locally if you want to exercise the full model service

All Python dependencies for local development are listed in `requirements.txt`.
Runtime dependencies for containers are specified in `requirements.runtime.txt`.

Configuration values (such as Redis host/port, rate limits, cache TTL,
and logging level) are managed via environment variables using
Pydantic `BaseSettings`. See `.env.example` for all supported
variables and example values.

## Quick Start (Local, Without Docker)

1. **Create and activate a virtual environment**

	```bash
	python -m venv .venv
	source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
	```

2. **Install dependencies**

	```bash
	pip install -r requirements.txt
	```

3. **Configure environment variables (optional but recommended)**

	Copy `.env.example` to `.env` and adjust values as needed:

	```bash
	cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
	```

	By default, the Docker Compose stack also uses environment
	variables defined in the compose file; you can override them by
	providing a `.env` file or setting variables in your shell.

3. **Start Redis** (if not using Docker)

	Make sure a Redis instance is running and accessible via the host/port configured in the environment (defaults usually align with `localhost:6379`).

4. **Run the API**

	```bash
	uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --reload
	```

5. **Run the worker in another terminal**

	```bash
	python -m app.workers.worker
	```

6. **Open the docs UI**

	- Swagger UI: `http://localhost:8000/docs`
	- ReDoc: `http://localhost:8000/redoc`

You can now send requests to `/analyze-image` and poll `/analysis-status/{job_id}` for results.

## Quick Start with Docker Compose

1. **Build and start the stack**

	```bash
	docker compose up --build -d
	```

	This starts three services:
	- `api` – FastAPI application (on port 8000)
	- `redis` – Redis server
	- `worker` – RQ worker process connected to Redis

2. **Verify health**

	```bash
	curl http://localhost:8000/health
	```

	You should see a JSON response indicating that the API, Redis, and queue are `"up"` when all dependencies are healthy, for example:

	```json
	{
	  "status": "ok",
	  "redis": "up",
	  "queue": "up"
	}
	```

	If Redis is unavailable, the endpoint still responds but reports a degraded state:

	```json
	{
	  "status": "degraded",
	  "redis": "down",
	  "queue": "down"
	}
	```

3. **Try the API**

	Use the examples in `docs/api-examples.md` or the interactive Swagger UI at `http://localhost:8000/docs`.

### Container Health Checks

The Docker Compose stack includes basic health checks for all
services:

- `api` – Periodically calls `/health` via `curl` to ensure the
	FastAPI application and its Redis/RQ dependencies are reachable.
- `redis` – Uses `redis-cli ping` to confirm the Redis server is
	accepting commands.
- `worker` – Checks that an `rq.worker` process is running inside the
	container, ensuring the background worker loop is alive.

These checks help orchestrators detect unhealthy containers and
restart them if necessary.

## Endpoints Overview

- `GET /health` – Liveness/Readiness check. Verifies connectivity to Redis and the RQ queue.
- `POST /analyze-image` – Accepts an image URL or base64-encoded content, enforces rate limiting, checks cache, and either returns a cached result or enqueues a background job.
- `GET /analysis-status/{job_id}` – Returns the status and (if available) result for a previously submitted analysis job.

See `docs/api-examples.md` for detailed request/response examples.![alt text](image.png)

## Rate Limiting

The API enforces a per-client sliding-window rate limit using Redis sorted sets. Configuration values include:

- `RATE_LIMIT_INTERVAL_SECONDS` – Window size in seconds
- `RATE_LIMIT_MAX_REQUESTS` – Maximum allowed requests per window per client

When the limit is exceeded, the API returns HTTP 429 with a structured error response and may include a `Retry-After` header.

## Caching

Analysis results are cached in Redis by image hash:
- Cache key: `image_cache:{image_hash}`
- TTL controlled by `CACHE_TTL_SECONDS`

If a request is made for an image that is still in cache, the API can immediately return a job marked as `COMPLETED` with `from_cache=true`, and the cached result is reused.

## Testing

The project includes unit and integration tests.

Run tests locally:

```bash
python -m pytest -q
```

Run tests in Docker (API container):

```bash
docker compose run --rm api bash scripts/run_tests.sh
```

See `docs/testing.md` for more information about test coverage and behavior.

## Screenshots (for Documentation/Submission)

The `docs/screenshots/` directory is intended for visual documentation. Suggested screenshots:

- Swagger UI overview page (`/docs`)
- Example `POST /analyze-image` request and response
- Example `GET /analysis-status/{job_id}` response in each state (PENDING/PROCESSING/COMPLETED)

You can capture these using your browser or an API client and save them into `docs/screenshots/` for inclusion in reports or presentations.

## Performance Notes

- **Asynchronous I/O:** The FastAPI app uses async endpoints where appropriate, allowing efficient handling of network-bound tasks (such as fetching images by URL).
- **Background processing:** Heavy work (image decoding and model inference) is offloaded to an RQ worker, keeping API responses snappy.
- **Caching:** Redis caching by image hash avoids repeated processing of identical images.
- **Rate limiting:** Protects the service from abuse and helps maintain predictable performance for legitimate clients.

For more architecture details, refer to `docs/architecture.md`.
