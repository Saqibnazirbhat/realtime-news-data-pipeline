# Data Engineering Platform — Real-time News Pipeline

[![CI](https://github.com/Saqibnazirbhat/realtime-news-data-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/Saqibnazirbhat/realtime-news-data-pipeline/actions/workflows/ci.yml)
[![Python 3.8](https://img.shields.io/badge/python-3.8-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A containerised data pipeline that continuously scrapes football/sport news from
RSS feeds, streams it through Kafka, persists and indexes it across MongoDB,
Elasticsearch and S3-compatible object storage, and serves it through a Django
REST API with full-text search.

The whole platform runs locally with a single command via Docker Compose.

## Table of contents

- [Architecture](#architecture)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quickstart](#quickstart)
- [Configuration & environment management](#configuration--environment-management)
- [Operations](#operations)
- [Observability](#observability)
- [Testing](#testing)
- [CI/CD](#cicd)
- [API service](#api-service)
- [Project structure](#project-structure)
- [Security notes](#security-notes)
- [Production upgrade roadmap](#production-upgrade-roadmap)
- [References](#references)
- [Contributing](#contributing)
- [License](#license)

## Architecture

![Architecture](./images/architecture_diagram.png)

The pipeline follows a **CQRS** pattern: writes land in MongoDB, change-data-capture
fans them out to read-optimised stores (Elasticsearch for search, MinIO for
archival), and the API reads exclusively from those stores.

## How it works

**1. Scraping (Airflow).** One DAG per language (`rss_news_en`, `rss_news_pl`, …)
runs on a staggered schedule producing micro-batches:

- A `ProxyPoolOperator` task scrapes and validates free proxies concurrently and
  stores the healthiest ones in Redis. Rotating proxies + user-agents reduces
  the chance of being blocked while scraping.
- An `RSSNewsOperator` task per feed fetches articles (through a validated proxy),
  validates quality, and publishes them to **Kafka topic A** (`rss_news`).

**2. Streaming (Kafka Connect).**

- **Mongo Sink** consumes topic A and upserts documents into MongoDB by `_id`.
- **Debezium Mongo Source** captures MongoDB changes into **Kafka topic B**.
- **Elasticsearch Sink** consumes topic B and upserts searchable documents.
- **S3-MinIO Sink** consumes topic B and archives records as partitioned JSON.

**3. Serving (Django REST Framework).** The API exposes the indexed news through
search endpoints behind an nginx reverse proxy.

## Tech stack

| Layer            | Technology                                            |
| ---------------- | ----------------------------------------------------- |
| Orchestration    | Apache Airflow                                        |
| Streaming        | Apache Kafka, Kafka Connect, Schema Registry, Zookeeper |
| CDC              | Debezium (MongoDB connector)                          |
| Storage          | MongoDB (replica set), Elasticsearch, MinIO (S3)      |
| Cache            | Redis (proxy pool)                                    |
| API              | Django REST Framework + nginx + uWSGI                 |
| Infra            | Docker, Docker Compose                                |
| CI               | GitHub Actions                                        |

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) with **at least 8 GB** of memory
  allocated to the Docker engine.
- Docker Compose v2 (bundled with modern Docker as `docker compose`).
- Python 3.8 (only needed to run the unit tests outside containers).

## Quickstart

```sh
# 1. Create your environment file from the template
cp .env.example .env
# (edit .env — at minimum set a real DJANGO_SECRET)

# 2. Build and start the whole stack (also initialises the MongoDB replica set)
./manage.sh up

# 3. Watch services come up
./manage.sh ps
./manage.sh logs
```

The API becomes available at <http://127.0.0.1:5000> and the Airflow UI at
<http://127.0.0.1:8080>.

## Configuration & environment management

All configuration is supplied through environment variables. Nothing secret is
baked into images.

- **`.env.example`** is the committed, documented template.
- **`.env`** is your local copy and is **gitignored** — never commit it.
- Airflow scraping parameters (Kafka brokers, Redis host, proxy settings, batch
  validation rules) are read from the environment by `airflow/dags/dags_config.py`,
  with safe Docker-network defaults, so the same code runs in any environment.
- The Django API validates its configuration on boot and **refuses to start with
  a default secret key when `DJANGO_DEBUG` is off**.

Generate a real Django secret key:

```sh
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

## Operations

`manage.sh` wraps `docker compose` and handles first-run MongoDB initialisation:

| Command               | Description                                            |
| --------------------- | ------------------------------------------------------ |
| `./manage.sh up`      | Build & start everything (initialises MongoDB).        |
| `./manage.sh stop`    | Stop containers without removing them.                 |
| `./manage.sh down`    | Remove containers & network — **data volumes kept**.   |
| `./manage.sh destroy` | Remove containers **and** data volumes (full reset).   |
| `./manage.sh ps`      | Show service status.                                   |
| `./manage.sh logs`    | Follow logs from all services.                         |

**Data durability.** Every stateful service (Postgres, MongoDB, Elasticsearch,
Kafka, Zookeeper, Redis, MinIO) writes to a named Docker volume, so data survives
`down` and restarts. Use `destroy` only when you want a clean slate.

**Self-healing.** Services declare healthchecks and `restart: unless-stopped`,
and dependents wait on `condition: service_healthy` instead of fixed `sleep`s, so
startup ordering is deterministic.

## Observability

- **Logging** is centralised. Airflow modules use a shared logger
  (`airflow/modules/log`) whose level is controlled by `LOG_LEVEL`
  (`DEBUG`/`INFO`/`WARNING`/`ERROR`); the Django API mirrors this via its
  `LOGGING` config. Logs stream to stdout for capture by Docker.
- **Healthchecks** expose readiness for every core service (`docker compose ps`).
- Container logs are rotated (`max-size: 10m`, `max-file: 3`).

## Testing

```sh
# Fast unit tests (no Docker) — Airflow scraping modules, with coverage
pip install -r airflow/requirements.txt
pytest airflow/modules/tests/ --cov=airflow/modules --cov-report=term-missing

# Lint
flake8 .

# Full suite including docker-based API integration tests
./run_tests.sh
```

With `make` available: `make test` (lint + unit), `make test-integration`.

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`) runs on every push/PR to `master`/`main`:

1. **lint** — `flake8` across the codebase.
2. **unit-tests** — Airflow-module tests with coverage (uploaded as an artifact).
3. **integration-tests** — spins up MongoDB, Elasticsearch and the API in Docker
   and runs the Django test suite (main branches only).

> This replaces the previous Travis CI + Coveralls setup.

## API service

See the detailed [API documentation](api). Example queries:

```text
# All news
http://127.0.0.1:5000/api/v1/news/

# Full-text search across title + description
http://127.0.0.1:5000/api/v1/news/?search=Robert%20Lewandowski

# Search within a specific field
http://127.0.0.1:5000/api/v1/news/?search=title|Lewandowski

# Filter by language
http://127.0.0.1:5000/api/v1/news/?search=lewandowski&language=pl
```

## Project structure

```text
.
├── airflow/            # Scraping DAGs, custom operators, and reusable modules
│   ├── dags/           #   DAG definitions + env-driven config
│   └── modules/        #   log, retry, parser, proxypool, rss_news, exceptions, tests
├── api/                # Django REST API, nginx reverse proxy, docs
├── connect/            # Kafka Connect image + connector definitions
├── kafka/ elastic/ minio/ mongo/ redis/   # Per-service images and init scripts
├── docker-compose.yml  # Service topology (volumes, healthchecks, limits)
├── manage.sh           # Stack lifecycle wrapper around docker compose
├── run_tests.sh        # Full local test run
├── Makefile            # Developer shortcuts
└── .github/workflows/  # CI pipeline
```

## Security notes

This is a reference/learning project; before any real deployment:

- **Rotate all credentials.** In this setup several Mongo/MinIO credentials use
  weak or username-equal passwords for convenience. Set distinct strong secrets in
  `.env`, and update `mongo/init.sh` and the connector configs in
  `connect/connectors/` accordingly.
- A Coveralls `repo_token` was previously committed in `.coveralls.yml` (now
  removed). **That token should be revoked** in your Coveralls account.
- Terminate TLS at the reverse proxy / load balancer; the API enables secure
  cookie and header settings automatically when `DJANGO_DEBUG` is off.

## Production upgrade roadmap

The changes in this repository harden the existing stack without changing major
component versions, so the working pipeline keeps running. The following larger
migrations are recommended next steps and should be done iteratively with the test
suite as a safety net:

- **Airflow 1.10 → 2.x** (the `puckel/docker-airflow` base image is unmaintained;
  move to the official `apache/airflow` image and the TaskFlow API).
- **Django 2.2 → 4.x** and replace the unmaintained `djongo` driver.
- **Kafka/Confluent 5.3 → latest** and migrate from Zookeeper to **KRaft**.
- **Python 3.8 → 3.11+** (3.8 is end-of-life).
- Pin base images by digest and switch the API image to a slim multi-stage build.
- Add centralised metrics/tracing (Prometheus + Grafana, OpenTelemetry).

## References

Inspired by the following articles and talks:

- [How we launched a data product in 60 days with AWS](https://towardsdatascience.com/launching-beta-data-product-within-two-month-with-aws-6ac6b55a9b5d)
- [Kafka Connect Elasticsearch Sink and Single Message Transformations](https://sap1ens.com/blog/2020/05/23/kafka-elasticsearch-sink-connector-and-the-power-of-single-message-transformations/)
- [Docker Tips and Tricks with Kafka Connect, ksqlDB, and Kafka](https://rmoff.net/2018/12/15/docker-tips-and-tricks-with-kafka-connect-ksqldb-and-kafka/)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow and quality
gates.

## License

Distributed under the MIT License. See [LICENSE](LICENSE).

---

This project builds on the original
[DataEngineeringProject by Damian Kliś](https://github.com/damklis/DataEngineeringProject),
modernised with production-grade tooling, CI/CD, and operational hardening.
