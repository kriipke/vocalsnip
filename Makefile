.PHONY: help install dev-install run test lint format check docker-build docker-run precommit-install

PORT ?= 8000

help:
	@echo "Common tasks:"
	@echo "  make install           # Install runtime deps"
	@echo "  make dev-install       # Install dev deps + pre-commit hooks"
	@echo "  make run               # Run API with uvicorn"
	@echo "  make test              # Run pytest"
	@echo "  make lint              # Ruff lint"
	@echo "  make format            # Black format"
	@echo "  make check             # Black --check + Ruff"
	@echo "  make docker-build      # Build Docker image"
	@echo "  make docker-run        # Run Docker container"

install:
	pip install -r requirements.txt

dev-install:
	pip install -r requirements-dev.txt
	pre-commit install

run:
	uvicorn app.main:app --host 0.0.0.0 --port $(PORT)

test:
	pytest -q

lint:
	ruff check app tests

format:
	black app tests

check:
	black --check app tests
	ruff check app tests

docker-build:
	docker build -t vocalsnip .

docker-run:
	docker run -p $(PORT):8000 vocalsnip

precommit-install:
	pre-commit install

