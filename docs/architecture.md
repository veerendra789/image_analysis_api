# Architecture

## Overview

The Image Analysis API is a FastAPI-based service for asynchronous image classification. It uses Redis for caching, rate limiting, and job tracking, and RQ (Redis Queue) for background processing.

High-level components:
- FastAPI web application (API service)
- Redis instance (shared data store)
- RQ worker process (background job executor)
- Optional PyTorch-based model for local development (heuristic fallback in containers)

## Component Diagram (Conceptual)

- Client (curl, Postman, browser, etc.)
  - Sends HTTP requests to the API service
- API service (FastAPI)
  - Exposes `/health`, `/analyze-image`, `/analysis-status/{job_id}`
  - Validates and parses requests
  - Enforces rate limiting using Redis
  - Computes an image hash and checks the cache
  - Enqueues jobs into RQ when needed
- Redis
  - Stores rate-limiter windows per client
  - Stores cached analysis results keyed by image hash
  - Stores job metadata (status, timestamps, error messages)
  - Backs the RQ queue
- RQ worker
  - Listens on the Redis-backed queue
  - Pulls analysis jobs
  - Reconstructs images from bytes
  - Runs the model service to get predictions
  - Updates job status and writes results to Redis

## Request Flow

1. **Client → `/analyze-image`**
   - Client submits a request either with an image URL or base64-encoded image bytes.
   - The API enforces the rate limit for the client identifier (by IP or header).
   - The API validates the payload and reconstructs the image.

2. **Hashing and Cache Check**
   - The image is normalized and hashed.
   - The cache service looks up a cached result for that image hash in Redis.
   - If a cached result exists, the job service records a synthetic "COMPLETED" job pointing to the cached result and returns the job id immediately.

3. **Background Job Creation (when cache miss)**
   - The job service generates a new job id and creates a `PENDING` job entry in Redis.
   - An RQ job is enqueued with the raw image bytes and job id.
   - The API returns the job id and an initial status so the client can poll.

4. **Worker Processing**
   - The RQ worker receives the job from Redis.
   - The worker marks the job `PROCESSING` in Redis.
   - The worker decodes the image bytes, runs the model service to produce a prediction payload, stores the result in the cache keyed by image hash, and marks the job `COMPLETED` with the prediction payload.

5. **Client Polls `/analysis-status/{job_id}`**
   - The status endpoint reads job metadata from Redis.
   - It returns the current state (`PENDING`, `PROCESSING`, `COMPLETED`, or `FAILED`) and any associated result or error message.

## Rate Limiting

The rate limiter uses a **sliding window** algorithm per client:

- For each client identifier, the service maintains a Redis sorted set `rate:{client_id}`.
- On each request:
  - Entries older than the configured window (e.g., 60 seconds) are removed.
  - The number of remaining entries is counted.
  - If the count is at or above the maximum allowed, a `RateLimitExceeded` exception is raised and translated into a 429 response.
  - Otherwise, a new unique entry for the current timestamp is added and the key is set to expire after the window.

Configuration values (window duration and max requests) are defined in the Settings class and can be adjusted via environment variables.

## Caching Layer

The cache is a simple **cache-aside** layer backed by Redis:

- Key format: `image_cache:{image_hash}`.
- Values: serialized prediction payloads.
- TTL: configurable via environment (`CACHE_TTL_SECONDS`).

Workflow:
- API checks the cache before enqueuing work.
- When the worker finishes processing an image, it stores the result in the cache.
- Repeated analysis requests for the same image will be served from cache, avoiding extra model inference.

## Job Lifecycle and Status Tracking

Job metadata is stored in Redis as a structured record, including:
- `job_id`
- `image_hash`
- `status` (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`)
- timestamps (created/updated)
- any result payload
- any error message
- whether the result came from cache

The status endpoint reads and returns this metadata, so clients can build a rich UI around job progress.

## Model Service

The model service is designed to work in two modes:

- **Local development (with PyTorch):**
  - Uses a pre-trained ResNet-18 from `torchvision`.
  - Images are resized/normalized and passed through the model to generate class probabilities and a top prediction.

- **Container/runtime (no PyTorch):**
  - To keep Docker images lean and avoid GPU-related dependency issues, the runtime image does **not** include PyTorch.
  - In this mode, the service falls back to a deterministic heuristic classifier that returns a structured prediction payload without requiring heavy ML libraries.

This design keeps local development realistic while ensuring that the container build is stable and lightweight.

## Logging and Error Handling

- A request-logging middleware records key information such as method, path, status code, latency, and client IP.
- Centralized exception handlers convert internal exceptions (e.g., `InvalidImageError`, `RateLimitExceeded`) into structured JSON error responses.
- Workers catch and record failures for jobs in Redis before re-raising exceptions.

## Deployment Model

Deployment is typically done with Docker Compose:

- `api` service runs the FastAPI application (via Uvicorn).
- `redis` service provides the backing data store and queue.
- `worker` service runs the RQ worker process.

Each service is configured via environment variables; see the README for details.
