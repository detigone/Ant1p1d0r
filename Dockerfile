FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

ARG INSTALL_LOCAL_MODEL=false
COPY pyproject.toml README.md ./
COPY src ./src
RUN if [ "$INSTALL_LOCAL_MODEL" = "true" ]; then \
      python -m pip install --no-cache-dir ".[local-model]"; \
    else \
      python -m pip install --no-cache-dir .; \
    fi

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data /app/models \
    && chown -R appuser:appuser /app

USER appuser
VOLUME ["/app/data", "/app/models"]

CMD ["ant1p1d0r-bot"]
