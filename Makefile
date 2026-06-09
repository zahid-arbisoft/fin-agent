.DEFAULT_GOAL := help
API := apps/api
UV  := uv --project $(API)

.PHONY: help bootstrap install dev up down logs ps migrate makemigration seed \
        test lint fmt fmt-check check db-shell clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

bootstrap: ## Init git submodules (langgraph source). Run once after clone.
	scripts/bootstrap.sh

install: ## Create venv + install deps (editable langgraph from submodule)
	$(UV) sync --extra dev

dev: ## Run the API locally with autoreload
	$(UV) run uvicorn finagent.main:app --reload

up: ## Start the full stack (db, redis, api) in the background
	docker compose up -d --build

down: ## Stop the stack
	docker compose down

logs: ## Tail all service logs
	docker compose logs -f

ps: ## Show running services
	docker compose ps

migrate: ## Apply DB migrations (inside the api container)
	docker compose run --rm api alembic upgrade head

makemigration: ## Autogenerate a migration: make makemigration m="add goals"
	$(UV) run alembic -c $(API)/alembic.ini revision --autogenerate -m "$(m)"

seed: ## Load synthetic demo data (inside the api container)
	docker compose run --rm api python -m finagent.seed --reset

test: ## Run the backend test suite
	$(UV) run pytest

lint: ## Lint with ruff (flake8/isort/pylint replacement)
	$(UV) run ruff check $(API)

fmt: ## Format + autofix with ruff (black/isort replacement)
	$(UV) run ruff format $(API)
	$(UV) run ruff check --fix $(API)

fmt-check: ## Verify formatting without changing files (CI)
	$(UV) run ruff format --check $(API)
	$(UV) run ruff check $(API)

check: fmt-check test ## Full local gate: format check + lint + tests

db-shell: ## Open a psql shell on the running db
	docker compose exec db psql -U finagent -d finagent

clean: ## Remove caches and the local stack volumes
	docker compose down -v
	find . -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
	rm -rf $(API)/.ruff_cache $(API)/.pytest_cache
