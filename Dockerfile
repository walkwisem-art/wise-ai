FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WISE_AI_ENABLED=0

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=app:app main.py .
COPY --chown=app:app static ./static

USER app
EXPOSE 8080
CMD ["sh", "-c", "waitress-serve --listen=0.0.0.0:${PORT:-8080} main:app"]
