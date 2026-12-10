FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 INSURE_DB=/app/var/predictions.sqlite3
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && mkdir -p /app/var && chown 10001:10001 /app/var
COPY --chown=10001:10001 app ./app
COPY --chown=10001:10001 src ./src
COPY --chown=10001:10001 artifacts ./artifacts
COPY --chown=10001:10001 train.py ./train.py
COPY --chown=10001:10001 config ./config
USER 10001:10001
EXPOSE 3000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
