.PHONY: up down test lint migrate simulate seed sim-data sim-seed sim-replay sim-video sim-e2e

up:
	docker compose -f infra/docker-compose.yml up -d

down:
	docker compose -f infra/docker-compose.yml down

migrate:
	uv run alembic upgrade head

test:
	uv run pytest

lint:
	uv run ruff check src tests
	uv run mypy src/siona_trace/core

simulate:
	uv run python scripts/simulate.py

seed:
	.venv/bin/python scripts/seed_from_sim.py

sim-data:
	.venv/bin/python sim/generate_world.py --seed 42

sim-seed:
	.venv/bin/python scripts/seed_from_sim.py

sim-replay:
	.venv/bin/python scripts/replay_mock.py --instant

sim-video:
	.venv/bin/python sim/render_cameras.py

sim-e2e:
	.venv/bin/pytest tests/e2e/test_incidents.py -v

ci:
	.venv/bin/ruff check src tests scripts sim
	.venv/bin/ruff format --check src tests scripts sim
	.venv/bin/mypy --strict src/siona_trace/core src/siona_trace/identity src/siona_trace/services
	.venv/bin/pytest -q
	cd web && npm run build
