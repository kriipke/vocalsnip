# Repository Guidelines

## Project Structure & Module Organization
- `app/`: FastAPI app and audio logic
  - `main.py`: API (`/health`, `/cuts`) and env-driven defaults
  - `audio_processing.py`: normalization, silence detection, ZIP packaging
- `tests/`: Pytest suite (unit + API) e.g. `test_audio_processing.py`
- `docs/`: Usage and architecture notes (`version-2.md`, roadmap)
- `requirements.txt`, `requirements-dev.txt`: runtime/dev deps
- `Dockerfile`: production image (installs `ffmpeg`, runs `uvicorn`)

## Build, Test, and Development Commands
- Install runtime: `pip install -r requirements.txt`
- Install dev: `pip install -r requirements-dev.txt`
- Run API: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- Run tests: `pytest`
- Docker: `docker build -t vocalsnip . && docker run -p 8000:8000 vocalsnip`

## Coding Style & Naming Conventions
- Python 3.11, 4-space indentation, PEP 8 style
- Use type hints; prefer small, pure functions
- Modules/files: `snake_case`; tests: `test_*.py`; constants: `UPPER_SNAKE_CASE`
- No formatter is configured; keep imports tidy and lines readable

## Testing Guidelines
- Framework: Pytest with FastAPI `TestClient`
- Place tests in `tests/`, name `test_*.py`, keep API and unit tests separate
- Cover: normalization edge cases, silence detection, archive manifest, HTTP responses
- Quick run: `pytest -q`; add focused tests when changing behavior

## Commit & Pull Request Guidelines
- Commit messages: concise imperative summary, include scope (e.g., "api:")
- PRs must include: purpose, before/after behavior, testing notes, and any docs updates
- Link related issues; attach sample requests or logs when touching `/cuts`

## Security & Configuration Tips
- Requires `ffmpeg` (pydub backend). Local: `apt-get install -y ffmpeg`
- Runtime env vars: `SILENCE_THRESHOLD_DBFS`, `MIN_SILENCE_MS`, `PADDING_MS`, `TARGET_PEAK_DBFS`, `NORMALIZE`, `PORT`
- API processes uploads in-memory; avoid writing temp files; validate inputs and handle empty uploads gracefully
