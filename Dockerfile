FROM python:3.12-slim-trixie AS documentation
WORKDIR /build
COPY mkdocs.yml .
COPY docs docs
RUN pip install --no-cache-dir mkdocs==1.6.1 mkdocs-material==9.8.2 && python -m mkdocs build

FROM python:3.12-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends postgresql-client && apt-get clean
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10101 movicaldas
COPY src src
COPY migrations migrations
COPY alembic.ini .
COPY web web
COPY --from=documentation /build/site site
RUN mkdir -p data backups && chown movicaldas:movicaldas data backups
USER movicaldas
EXPOSE 8000
CMD ["uvicorn", "movicaldas.main:app", "--host", "0.0.0.0", "--port", "8000"]
