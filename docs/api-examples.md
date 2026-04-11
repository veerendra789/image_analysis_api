# API Examples

This document shows example requests and responses for the main endpoints of the Image Analysis API.

Base URL examples:
- Local development: `http://localhost:8000`
- Docker Compose (default): `http://localhost:8000`

## Health Check

### Request

```bash
curl -X GET "http://localhost:8000/health" -H "accept: application/json"
```

### Typical Response

```json
{
  "status": "ok",
  "redis": "up",
  "queue": "up"
}
```

If Redis is unavailable, the service responds with a degraded status instead of failing the request:

```json
{
  "status": "degraded",
  "redis": "down",
  "queue": "down"
}
```

## Analyze Image

Endpoint: `POST /analyze-image`

You can submit either an image URL or a base64-encoded image.

### Example: Analyze by URL

```bash
curl -X POST "http://localhost:8000/analyze-image" \
  -H "Content-Type: application/json" \
  -d '{
        "image_url": "https://example.com/sample-image.jpg"
      }'
```

### Example: Analyze by Base64

```bash
# Encode an image file to base64 (Linux/macOS):
# base64 sample.jpg > sample.b64

curl -X POST "http://localhost:8000/analyze-image" \
  -H "Content-Type: application/json" \
  -d '{
        "image_base64": "<BASE64_STRING_HERE>"
      }'
```

### Typical Response (job accepted)

```json
{
  "job_id": "8a5b3b0c-0be9-4c5d-9ef3-2e0fb2e5a639",
  "status": "PENDING",
  "from_cache": false
}
```

If the image has already been analyzed recently and the result is still in cache, you may see:

```json
{
  "job_id": "e4f1d68c-4a3b-4c8e-91de-62f8f2b0fe12",
  "status": "COMPLETED",
  "from_cache": true
}
```

In that case, you can immediately call the status endpoint to retrieve the prediction.

## Check Analysis Status

Endpoint: `GET /analysis-status/{job_id}`

### Example

```bash
curl -X GET "http://localhost:8000/analysis-status/8a5b3b0c-0be9-4c5d-9ef3-2e0fb2e5a639" \
  -H "accept: application/json"
```

### Possible Responses

**Pending:**

```json
{
  "job_id": "8a5b3b0c-0be9-4c5d-9ef3-2e0fb2e5a639",
  "status": "PENDING",
  "from_cache": false
}
```

**Processing:**

```json
{
  "job_id": "8a5b3b0c-0be9-4c5d-9ef3-2e0fb2e5a639",
  "status": "PROCESSING",
  "from_cache": false
}
```

**Completed:** (structure of `result` depends on the model/heuristic implementation)

```json
{
  "job_id": "8a5b3b0c-0be9-4c5d-9ef3-2e0fb2e5a639",
  "status": "COMPLETED",
  "from_cache": false,
  "result": {
    "label": "cat",
    "confidence": 0.94
  }
}
```

**Failed:**

```json
{
  "job_id": "8a5b3b0c-0be9-4c5d-9ef3-2e0fb2e5a639",
  "status": "FAILED",
  "error": "Task received invalid image bytes"
}
```

## Rate Limit Errors

If you send too many requests within the configured time window, the API will respond with HTTP 429.

### Example Response

```json
{
  "detail": "Rate limit exceeded: max <N> requests per <window> seconds"
}
```

A `Retry-After` header may be included to indicate approximately how many seconds to wait before retrying.

## OpenAPI / Swagger UI

When running locally or via Docker, you can explore and try out the API interactively using the automatically generated docs:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

These UIs are useful targets for screenshots (see the README and testing documentation).
