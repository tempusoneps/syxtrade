FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Ho_Chi_Minh \
    UV_LINK_MODE=copy

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev

COPY core ./core
COPY lib ./lib
COPY scripts ./scripts
COPY strategies ./strategies
COPY run.py run-cron.py backtest.py ./

RUN mkdir -p /app/logs

ENTRYPOINT ["uv", "run", "--no-sync", "python", "run.py"]
CMD ["-s", "base"]
