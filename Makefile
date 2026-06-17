.PHONY: install dev worker up down logs migrate test lint format

install:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt

dev:
	INIT_DB=1 .venv/bin/uvicorn app.main:app --reload --port 8000

worker:
	.venv/bin/celery -A app.worker.celery_app worker --loglevel=info

up:
	docker-compose up --build

down:
	docker-compose down -v

logs:
	docker-compose logs -f

migrate:
	.venv/bin/alembic upgrade head

test:
	.venv/bin/pytest -q

lint:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .

format:
	.venv/bin/ruff format .
