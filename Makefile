UV ?= uv
UV_RUN = $(UV) run --locked

SRC = src/pyselector
TESTS = tests

.PHONY: sync test test-fast coverage coverage-html lint format format-check typecheck check build ci clean

# Dependencies
sync:
	$(UV) sync --locked --all-groups

# Tests
test:
	$(UV_RUN) pytest $(TESTS) -v

test-fast:
	$(UV_RUN) pytest -q $(TESTS)

# Coverage
coverage:
	$(UV_RUN) pytest $(TESTS) --cov=pyselector --cov-branch --cov-report=term-missing

coverage-html:
	$(UV_RUN) pytest $(TESTS) --cov=pyselector --cov-branch --cov-report=term-missing --cov-report=html

# Code quality
lint:
	$(UV_RUN) ruff check $(SRC) $(TESTS)

format:
	$(UV_RUN) ruff format $(SRC) $(TESTS)

format-check:
	$(UV_RUN) ruff format --check $(SRC) $(TESTS)

typecheck:
	$(UV_RUN) ty check $(SRC) $(TESTS)

# Run all checks
check: lint format-check typecheck test

# Build distributions
build:
	$(UV) build

# CI
ci: sync lint format-check typecheck coverage build
	uv sync --locked --all-groups
	uv run --locked prek run --fail-fast --show-diff-on-failure --no-progress
	uv run --locked pytest
	uv build
	git diff --exit-code

# Cleanup
clean:
	rm -rf .coverage htmlcov .pytest_cache .ruff_cache build dist
