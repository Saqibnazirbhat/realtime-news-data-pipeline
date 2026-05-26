#!/usr/bin/env bash
#
# Thin wrapper around `docker compose` that orchestrates first-time startup,
# including the one-off MongoDB replica-set / user initialisation that must
# run before the Kafka connectors and API can use the database.
set -euo pipefail

# Prefer the Docker Compose v2 plugin; fall back to the legacy binary.
if docker compose version >/dev/null 2>&1; then
    COMPOSE="docker compose"
else
    COMPOSE="docker-compose"
fi

wait_for_healthy() {
    service="$1"
    echo "Waiting for '${service}' to become healthy..."
    for _ in $(seq 1 60); do
        status="$(docker inspect -f '{{.State.Health.Status}}' "${service}" 2>/dev/null || echo "starting")"
        if [ "${status}" = "healthy" ]; then
            echo "'${service}' is healthy."
            return 0
        fi
        sleep 5
    done
    echo "Timed out waiting for '${service}' to become healthy." >&2
    return 1
}

command="${1:-help}"

case "${command}" in
    up)
        echo "Creating infrastructure..."
        ${COMPOSE} up -d mongo
        wait_for_healthy mongo
        echo "Initialising MongoDB replica set and users..."
        docker exec mongo sh /usr/local/bin/init.sh
        ${COMPOSE} up -d
        echo "Done. Track startup with: ./manage.sh logs"
        ;;
    stop)
        echo "Stopping infrastructure..."
        ${COMPOSE} stop
        ;;
    down)
        echo "Deleting infrastructure (volumes preserved)..."
        ${COMPOSE} down
        ;;
    destroy)
        echo "Deleting infrastructure AND all data volumes..."
        ${COMPOSE} down -v
        ;;
    ps)
        ${COMPOSE} ps
        ;;
    logs)
        ${COMPOSE} logs -f --tail=100
        ;;
    *)
        echo "Usage: ./manage.sh {up|stop|down|destroy|ps|logs}"
        echo "  up       Build and start the full stack (initialises MongoDB)."
        echo "  stop     Stop containers without removing them."
        echo "  down     Remove containers and network (data volumes kept)."
        echo "  destroy  Remove containers AND data volumes (full reset)."
        echo "  ps       Show service status."
        echo "  logs     Follow logs from all services."
        ;;
esac
