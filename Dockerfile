# ---- Stage 1: build the React app ----
FROM node:22-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Django + Gunicorn serving API and the built frontend ----
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ backend/
COPY sample_data/ sample_data/
COPY --from=frontend /app/frontend/dist frontend/dist
WORKDIR /app/backend
RUN DJANGO_SECRET_KEY=build-only DATABASE_URL=sqlite:///build.db python manage.py collectstatic --noinput
EXPOSE 8000
# Migrations run on every start (idempotent); seed_demo is idempotent too but is run manually (see README).
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120 --access-logfile -"]
