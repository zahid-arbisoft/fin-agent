# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

# uv: fast Python package manager (copied from the official distroless image).
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install dependencies first (better layer caching). --no-sources makes the image
# pull langgraph from PyPI instead of the local submodule, so the build context
# does NOT need external/langgraph. Local dev still uses the editable submodule.
COPY pyproject.toml README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-sources --no-install-project --no-dev

# Now the source.
COPY src ./src
COPY alembic ./alembic
COPY alembic.ini ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-sources --no-dev

EXPOSE 8000
CMD ["uvicorn", "finagent.main:app", "--host", "0.0.0.0", "--port", "8000"]
