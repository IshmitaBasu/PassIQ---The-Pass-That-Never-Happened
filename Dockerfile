FROM python:3.11-slim AS runtime

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PASSIQ_PROJECT_ROOT=/app \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev

COPY app ./app
COPY configs ./configs

ARG PASSIQ_ARTIFACT_ROOT=.run/fixture
COPY ${PASSIQ_ARTIFACT_ROOT}/data/gold ./data/gold
COPY ${PASSIQ_ARTIFACT_ROOT}/manifests ./manifests
COPY ${PASSIQ_ARTIFACT_ROOT}/models ./models
COPY ${PASSIQ_ARTIFACT_ROOT}/reports/evaluation ./reports/evaluation
COPY ${PASSIQ_ARTIFACT_ROOT}/reports/media ./reports/media

RUN test -s data/gold/decision_rankings.parquet \
    && test -s data/gold/passiq.duckdb \
    && useradd --create-home --uid 10001 passiq \
    && mkdir -p reports/dashboard_cache reports/media \
    && chown -R passiq:passiq /app

USER passiq
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=3)"

ENTRYPOINT ["streamlit", "run", "app/Home.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
