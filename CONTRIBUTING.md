# Contributing

Thanks for your interest in improving this project! This guide covers the
local workflow and quality gates.

## Development setup

1. Fork and clone the repository.
2. Copy the environment template and adjust values as needed:
   ```sh
   cp .env.example .env
   ```
3. (Optional) Create a virtualenv and install the Airflow module dependencies
   so you can run the unit tests locally:
   ```sh
   python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r airflow/requirements.txt
   ```
4. Install the git hooks:
   ```sh
   pip install pre-commit && pre-commit install
   ```

## Quality gates

All of these run in CI (`.github/workflows/ci.yml`) and must pass:

| Check              | Command                                                              |
| ------------------ | -------------------------------------------------------------------- |
| Lint               | `flake8 .`                                                           |
| Unit tests         | `pytest airflow/modules/tests/ --cov=airflow/modules`               |
| Integration tests  | `make test-integration` (requires Docker)                            |

With `make` available you can simply run:

```sh
make lint        # flake8
make test-unit   # module unit tests + coverage
make test        # lint + unit tests
```

## Coding standards

- Code is linted with **flake8** (`max-line-length = 100`, see `.flake8`).
- Prefer typed, domain-specific exceptions (`airflow/modules/exceptions`) over
  catching bare `Exception`.
- Use the shared logger (`from log import log`) rather than `print`.
- Add or update tests for any behaviour change. New scraping logic lives in
  `airflow/modules`; its tests live in `airflow/modules/tests`.

## Pull requests

1. Create a feature branch: `git checkout -b feature/my-change`.
2. Keep commits focused and write clear messages.
3. Ensure CI is green before requesting review.
4. Open the PR against `master`.
