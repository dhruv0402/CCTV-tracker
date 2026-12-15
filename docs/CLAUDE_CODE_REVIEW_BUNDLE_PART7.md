# Siona Trace — Code Review Bundle Part 7 (Missing Pieces)

## `alembic.ini`

```ini
[alembic]
script_location = migrations
prepend_sys_path = .
version_path_separator = os
sqlalchemy.url = postgresql+psycopg2://siona:siona_dev_pw@localhost:5432/siona_trace

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers = console
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S

```

## `.gitignore`

```text
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
.env
*.mp4
*.jpg
*.png
models/weights/
data/raw/
sim/output/
dist/
build/
.DS_Store

```

## `web/vite.config.ts`

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/v1": "http://localhost:8000",
    },
  },
});

```

## `web/package-lock.json`

Present (92775 bytes).


## Missing
- `tests/conftest.py`
- `uv.lock`
- `Dockerfile`
- `infra/Dockerfile`
- `infra/Dockerfile.api`
- `infra/Dockerfile.web`
