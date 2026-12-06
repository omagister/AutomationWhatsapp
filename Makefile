.PHONY: help install dev test lint format clean docker-up docker-down docker-logs

help:
	@echo "AutomationWhatsapp - Makefile Commands"
	@echo "======================================"
	@echo ""
	@echo "Development:"
	@echo "  make install       - Install dependencies"
	@echo "  make dev           - Start development server"
	@echo "  make test          - Run tests"
	@echo "  make test-cov      - Run tests with coverage report"
	@echo "  make lint          - Run linters (black, flake8, isort)"
	@echo "  make format        - Format code (black, isort)"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up     - Start Docker containers"
	@echo "  make docker-down   - Stop Docker containers"
	@echo "  make docker-logs   - View Docker logs"
	@echo "  make docker-build  - Build Docker image"
	@echo ""
	@echo "Utils:"
	@echo "  make clean         - Remove Python cache files"
	@echo "  make pre-commit    - Install pre-commit hooks"

install:
	pip install -r requirements.txt

dev:
	uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=src --cov-report=html

lint:
	black --check src/
	flake8 src/
	isort --check-only src/

format:
	black src/ tests/
	isort src/ tests/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".coverage" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +

docker-build:
	docker build -t automacao-whatsapp:latest .

docker-up:
	docker-compose up -d
	@echo "Services starting... Check logs with: make docker-logs"

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-logs-api:
	docker-compose logs -f api

docker-logs-celery:
	docker-compose logs -f celery

docker-exec-api:
	docker-compose exec api bash

docker-exec-db:
	docker-compose exec db psql -U postgres -d whatsapp_db

pre-commit:
	pre-commit install
	pre-commit run --all-files

freeze:
	pip freeze > requirements-lock.txt

check:
	@echo "Running checks..."
	$(MAKE) lint
	$(MAKE) test

all: clean install lint test
	@echo "✅ All checks passed!"
