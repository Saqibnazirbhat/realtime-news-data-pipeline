# Developer entry points. On Windows without `make`, use ./manage.sh for the
# stack commands and run the pip/pytest/flake8 commands shown below directly.
.PHONY: help up stop down destroy ps logs build lint test test-unit test-integration

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

up:  ## Build and start the full stack (initialises MongoDB)
	./manage.sh up

stop:  ## Stop all services
	./manage.sh stop

down:  ## Remove containers and network (data volumes kept)
	./manage.sh down

destroy:  ## Remove containers AND data volumes (full reset)
	./manage.sh destroy

ps:  ## Show service status
	./manage.sh ps

logs:  ## Follow logs from all services
	./manage.sh logs

build:  ## Build all images
	docker compose build

lint:  ## Run flake8 over the codebase
	flake8 .

test-unit:  ## Run fast Airflow-module unit tests with coverage
	pip install -r airflow/requirements.txt
	pytest airflow/modules/tests/ --cov=airflow/modules --cov-report=term-missing

test-integration:  ## Run the docker-based API tests
	cp -n .env.example .env || true
	docker compose up -d mongo elasticsearch
	docker exec mongo /usr/local/bin/init.sh || true
	docker compose up -d api
	docker exec api ./manage.py test -k

test: lint test-unit  ## Run lint + unit tests
