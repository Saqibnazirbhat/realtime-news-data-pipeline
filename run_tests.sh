#!/usr/bin/env bash
#
# Full local test run: lint + Airflow-module unit tests + docker-based API
# integration tests. Mirrors what CI does (.github/workflows/ci.yml).
set -euo pipefail

if docker compose version >/dev/null 2>&1; then
    COMPOSE="docker compose"
else
    COMPOSE="docker-compose"
fi

echo "==> Installing module dependencies"
pip install -r airflow/requirements.txt

echo "==> Lint"
flake8 .

echo "==> Unit tests (Airflow modules)"
pytest airflow/modules/tests/ --cov=airflow/modules --cov-report=term-missing

echo "==> Integration tests (API + MongoDB + Elasticsearch)"
[ -f .env ] || cp .env.example .env
${COMPOSE} up -d mongo elasticsearch

echo "Waiting for MongoDB to become healthy..."
for _ in $(seq 1 30); do
    status="$(docker inspect -f '{{.State.Health.Status}}' mongo 2>/dev/null || echo starting)"
    [ "$status" = "healthy" ] && break
    sleep 5
done
docker exec mongo sh /usr/local/bin/init.sh

${COMPOSE} up -d api
sleep 30
docker exec api ./manage.py test -k

echo "==> Tearing down"
${COMPOSE} down
