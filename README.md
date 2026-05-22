# BatchFlow

Django REST API for creating tenant-scoped text-analysis batches and processing
items asynchronously with Celery.

## Run with Docker

```bash
docker compose up --build
```

The API starts on `http://localhost:8000`.

## API

Create a batch:

```bash
curl -X POST http://localhost:8000/api/batches \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: tenant-1" \
  -H "Idempotency-Key: request-1" \
  -d '{"items":[{"item_key":"one","text":"hello"}]}'
```

Check status:

```bash
curl http://localhost:8000/api/batches/<batch_id> \
  -H "X-Tenant-ID: tenant-1"
```

## Local Checks

```bash
cd app
../app/venv/bin/python manage.py check
../app/venv/bin/python manage.py test batches
```
