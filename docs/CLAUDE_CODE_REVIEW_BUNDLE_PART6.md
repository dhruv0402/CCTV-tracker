# Siona Trace — Code Review Bundle Part 6 (Config & Infra)

## `pyproject.toml`

```toml
[project]
name = "siona-trace"
version = "0.1.0"
description = "Siona Trace: CCTV face-recognition detection and decision-support system for incident investigation"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "pydantic>=2.7.0,<3.0.0",
    "pydantic-settings>=2.2.1,<3.0.0",
    "sqlalchemy[asyncio]>=2.0.29,<3.0.0",
    "asyncpg>=0.29.0,<1.0.0",
    "psycopg2-binary>=2.9.9,<3.0.0",
    "alembic>=1.13.1,<2.0.0",
    "pgvector>=0.2.5,<1.0.0",
    "nats-py>=2.7.2,<3.0.0",
    "minio>=7.2.5,<8.0.0",
    "python-ulid>=2.4.0,<3.0.0",
    "structlog>=24.1.0,<25.0.0",
    "pyyaml>=6.0.1,<7.0.0",
    "numpy>=1.26.0,<3.0.0",
    "opencv-python-headless>=4.9.0,<5.0.0",
    "onnxruntime>=1.17.0,<2.0.0",
    "fastapi>=0.111.0,<1.0.0",
    "uvicorn[standard]>=0.29.0,<1.0.0",
    "python-multipart>=0.0.9,<1.0.0",
    "argon2-cffi>=23.1.0,<24.0.0",
    "pyotp>=2.9.0,<3.0.0",
    "pyjwt>=2.8.0,<3.0.0",
    "cryptography>=42.0.0,<44.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.1.1,<9.0.0",
    "pytest-asyncio>=0.23.6,<1.0.0",
    "ruff>=0.4.1,<1.0.0",
    "mypy>=1.10.0,<2.0.0",
    "types-PyYAML>=6.0.12.20240311,<7.0.0",
    "pip-audit>=2.7.3,<3.0.0",
    "httpx>=0.27.0,<1.0.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/siona_trace"]

[tool.ruff]
target-version = "py311"
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]
ignore = ["B008"]

[tool.mypy]
python_version = "3.12"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[[tool.mypy.overrides]]
module = [
    "siona_trace.core.*",
    "siona_trace.identity.*",
    "siona_trace.services.*",
]
strict = true

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
asyncio_mode = "auto"

```

## `Makefile`

```makefile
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

```

## `infra/config.example.yml`

```yaml
site:
  site_id: plant-1
  name: "Sample Plant 1"
  timezone: "Asia/Kolkata"

zones:
  - zone_id: z-entrance
    name: "Main Entrance"
    sensitivity: GENERAL
    recognition_enabled: true
  - zone_id: z-restroom
    name: "Restroom Corridor"
    sensitivity: GENERAL
    recognition_enabled: false  # Excluded zone: dropped at ingestion

cameras:
  - camera_id: cam-01
    zone_id: z-entrance
    name: "Gate 1 Entry"
    camera_class: ENTRANCE
    source_ref: "data/sample_gate.mp4"
    sample_fps: 5

topology:
  - from_camera: cam-01
    to_camera: cam-02
    min_gap_s: 3.0
    max_gap_s: 30.0

```

## `infra/prometheus.yml`

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: "siona-trace-api"
    static_configs:
      - targets: ["host.docker.internal:8000"]

```

## `web/package.json`

```json
{
  "name": "siona-trace-web",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc --noEmit && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "@tanstack/react-query": "^5.32.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.23.0"
  },
  "devDependencies": {
    "@types/react": "^18.3.1",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.2.1",
    "autoprefixer": "^10.4.19",
    "postcss": "^8.4.38",
    "tailwindcss": "^3.4.3",
    "typescript": "^5.4.5",
    "vite": "^5.2.11"
  }
}

```

## `.pre-commit-config.yaml`

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.1
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.18.2
    hooks:
      - id: gitleaks

```
