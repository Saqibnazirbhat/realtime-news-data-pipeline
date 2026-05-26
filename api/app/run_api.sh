#!/bin/sh
set -e

echo "Starting API..."

echo "Waiting for Elasticsearch at ${ELASTIC_HOST}:9200..."
until [ "$(curl -s -o /dev/null -w '%{http_code}' "http://${ELASTIC_HOST}:9200")" = "200" ]; do
  echo "$(date) Elasticsearch not ready yet (waiting for HTTP 200)..."
  sleep 5
done
echo "$(date) Elasticsearch is ready."

# Run schema migrations synchronously BEFORE serving traffic. The previous
# version backgrounded these with '&', so uWSGI could start handling requests
# against an un-migrated database.
echo "Applying database migrations..."
python manage.py makemigrations
python manage.py migrate --run-syncdb

echo "Creating Elasticsearch index (ignored if it already exists)..."
python manage.py search_index --create || echo "Index already exists, continuing."

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Starting uWSGI..."
exec uwsgi --socket :8000 --master --enable-threads --module core.wsgi
