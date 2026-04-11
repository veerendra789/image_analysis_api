# Testing

This project includes a test suite built with `pytest` and `fakeredis` to validate both unit-level behavior and integration flows.

## Test Structure

- `tests/unit/`
  - Focused tests for individual services (hashing, validation, rate limiting, caching, model service, RQ tasks, etc.).
- `tests/integration/`
  - End-to-end tests that exercise the FastAPI application using a TestClient.
  - Cover `/health`, `/analyze-image`, `/analysis-status/{job_id}`, rate limiting, and cache behavior.

The goal is to ensure correctness of:
- Request validation and error handling
- Rate limiting logic
- Caching and job lifecycle semantics
- Background task behavior

## Running Tests Locally

### 1. Create and Activate a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Test Suite

```bash
python -m pytest -q
```

This uses the local Python environment, including optional heavy dependencies such as PyTorch (if installed).

## Running Tests in Docker

The repository includes a helper script to run tests inside the API container using the runtime dependency set.

### 1. Build and Start Services

```bash
docker compose up --build -d
```

### 2. Run Tests Inside the API Container

```bash
docker compose run --rm api bash scripts/run_tests.sh
```

This command:
- Uses the dependencies from `requirements.runtime.txt`.
- Executes `python -m pytest` inside the container.

## Notes on Model Testing

Because the Docker runtime image intentionally omits heavy ML libraries (such as PyTorch), the model service and its tests are designed to work in two modes:

- **Local (with PyTorch):**
  - If you install PyTorch and torchvision in your local environment, the model service can use a real pre-trained model.
- **Runtime (without PyTorch):**
  - Inside Docker, the project relies on a heuristic or dummy model implementation.
  - Unit tests inject a dummy model where appropriate so tests remain valid without PyTorch.

This strategy keeps container images lightweight while retaining strong test coverage and realistic behavior locally.

## Coverage Expectations

Tests cover:
- Happy-path and error-path behavior for each endpoint.
- Correct enforcement of rate limits (including sliding window semantics).
- Proper use of Redis for caching and job status tracking.
- Worker task behavior for well-formed and malformed images.

You can extend the test suite with additional cases (for example, more edge cases on image formats or network failures when fetching URLs) as needed.
