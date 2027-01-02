FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN useradd --create-home --shell /bin/bash agentforge

COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/

RUN pip install --no-cache-dir ".[server]" \
    && mkdir -p /data \
    && chown -R agentforge:agentforge /app /data

USER agentforge

EXPOSE 8000

CMD ["uvicorn", "agentforge.server.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
