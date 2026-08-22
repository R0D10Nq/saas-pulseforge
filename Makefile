.PHONY: up down build restart logs ps test lint check migrate migration seed shell clean

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

restart:
	docker compose restart

logs:
	docker compose logs -f

ps:
	docker compose ps

migrate:
	docker compose exec backend alembic upgrade head

migration:
	docker compose exec backend alembic revision --autogenerate -m "$(m)"

seed:
	docker compose exec backend python -m app.scripts.seed

shell:
	docker compose exec backend /bin/sh

test:
	cd backend && pytest -v --cov=app

lint:
	cd backend && ruff check .
	cd frontend && npm run lint

check: lint test
	cd frontend && npm run build

clean:
	docker compose down -v
	rm -rf backend/.pytest_cache backend/.ruff_cache frontend/dist frontend/node_modules
