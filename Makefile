# Development tasks for wagtail-django-admin. Requires uv (https://docs.astral.sh/uv/).
# `make help` lists the targets; `make check` runs every CI gate.

UV ?= uv
SRC := wagtail_django_admin tests sandbox
# Python files changed in the working tree or staged (formatting is applied
# per touched file; the codebase is not mass-reformatted).
CHANGED_PY = $(shell git diff --name-only --diff-filter=ACMR HEAD -- '*.py' | grep -v '/migrations/')

.PHONY: help install test test-ci lint lint-all format format-check security audit check tox sandbox lock

help:  ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-13s %s\n", $$1, $$2}'

install:  ## Create .venv from uv.lock (exact versions) with the dev tools
	$(UV) sync --frozen

lock:  ## Re-resolve uv.lock (commit it on its own, with the reason)
	$(UV) lock

test:  ## Run the test suite (in-memory SQLite unless WAGTAIL_DJANGO_ADMIN_TEST_DATABASE_URL is set)
	$(UV) run --frozen pytest

test-ci:  ## Tests with the coverage floor (gate)
	$(UV) run --frozen pytest --cov --cov-report=term

lint:  ## Real errors only: pyflakes + syntax (gate)
	$(UV) run --frozen ruff check --select F,E9 $(SRC)

lint-all:  ## Full configured ruff rule set (report only, not a gate yet)
	-$(UV) run --frozen ruff check $(SRC) --statistics

format:  ## ruff format the Python files you changed
	@test -z "$(CHANGED_PY)" || $(UV) run --frozen ruff format $(CHANGED_PY)

format-check:  ## Check formatting of the Python files you changed
	@test -z "$(CHANGED_PY)" || $(UV) run --frozen ruff format --check $(CHANGED_PY)

security:  ## bandit: fail on High severity (gate)
	$(UV) run --frozen bandit -q -c pyproject.toml -r wagtail_django_admin -lll

audit:  ## pip-audit the locked dependencies for known vulnerabilities (gate)
	$(UV) export --frozen --no-emit-project --format requirements-txt > .audit-requirements.txt
	$(UV) run --frozen pip-audit --disable-pip --require-hashes -r .audit-requirements.txt; \
		status=$$?; rm -f .audit-requirements.txt; exit $$status

check: lint security audit test-ci  ## Every CI gate

tox:  ## Full Python/Django/Wagtail matrix (see tox.ini)
	$(UV) run --frozen tox

sandbox:  ## Migrate, seed (admin/admin, editor/editor) and run the sandbox on http://127.0.0.1:8002
	cd sandbox && $(UV) run --frozen python manage.py migrate --noinput
	cd sandbox && $(UV) run --frozen python manage.py seed_sandbox
	cd sandbox && $(UV) run --frozen python manage.py runserver 127.0.0.1:8002
