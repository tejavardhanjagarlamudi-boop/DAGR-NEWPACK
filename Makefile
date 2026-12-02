.PHONY: setup seed dev-backend dev-frontend test test-backend test-frontend lint typecheck docker-up docker-down

PYTHON ?= ../.venv/Scripts/python.exe

setup:
	$(PYTHON) scripts/generate_sample_data.py
	$(PYTHON) -m alembic -c backend/alembic.ini upgrade head
	cd frontend && npm install

seed:
	$(PYTHON) scripts/seed.py

dev-backend:
	$(PYTHON) -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8090 --reload

dev-frontend:
	cd frontend && npm run dev

typecheck:
	$(PYTHON) -m mypy backend/app

test-backend:
	$(PYTHON) -m pytest -v backend/tests

test-frontend:
	cd frontend && npm run lint && npm run build && npm test

test: typecheck test-backend test-frontend

lint:
	cd frontend && npm run lint

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
