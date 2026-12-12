# Build context is the repository root so the backend can read the same seed JSON as local dev.
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /srv/backend

# Timestamps are naive wall-clock strings; keep the container on the demo's timezone.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

# Dependencies first so source edits do not invalidate the layer.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/ /srv/backend/
COPY data/ /srv/data/

# Mirror the local repository layout: REPO_ROOT is /srv for both the seeds and the database.
ENV DATA_DIR=/srv/data \
    DB_PATH=/srv/backend/var/claimdesk.db \
    TZ=Asia/Kolkata

EXPOSE 8000

CMD ["uv", "run", "--no-dev", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
