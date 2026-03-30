# rollup Makefile
#
# Targets:
#   make build       - Build pip package (wheel and sdist)
#   make test        - Run tests with coverage
#   make lint        - Run pylint
#   make install     - Install from source
#   make install-dev - Install in development mode with test deps
#   make clean       - Remove build artifacts
#   make all         - Run lint, test, and build
#
# Environment variables:
#   VERSION          - Package version (default: 0.1.0)

PACKAGE_NAME = rollup
VERSION ?= 0.1.0
PYTHON = python3
PIP = pip3

.PHONY: all build test lint install install-dev clean help set-version docker-build docker-run

all: lint test build

help:
	@echo "rollup build targets:"
	@echo "  make build       - Build pip package (wheel and sdist)"
	@echo "  make test        - Run tests with coverage"
	@echo "  make lint        - Run pylint"
	@echo "  make install     - Install from source"
	@echo "  make install-dev - Install in development mode with test deps"
	@echo "  make clean       - Remove build artifacts"
	@echo "  make all         - Run lint, test, and build"
	@echo "  make docker-build - Build Docker image"
	@echo "  make docker-run   - Run CLI in Docker (pass ARGS=... for flags)"
	@echo "  make set-version  - Update version in source files"
	@echo ""
	@echo "Environment variables:"
	@echo "  VERSION          - Package version (default: 0.1.0, current: $(VERSION))"
	@echo "  ARGS             - CLI arguments for docker-run (e.g. ARGS='--last-days 7')"

build:
	$(PYTHON) -m build

test:
	$(PYTHON) -m pytest -v

lint:
	pylint src/rollup/

install:
	$(PIP) install .

install-dev:
	$(PIP) install -e ".[test]"

uninstall:
	$(PIP) uninstall -y $(PACKAGE_NAME)

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf src/*.egg-info/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

set-version:
	@echo "Setting version to $(VERSION)"
	sed -i 's/^version = ".*"/version = "$(VERSION)"/' pyproject.toml
	@echo "Updated pyproject.toml"

docker-build:
	docker build -t $(PACKAGE_NAME):$(VERSION) .

docker-run:
	docker run --rm \
		-e JIRA_EMAIL -e JIRA_API_TOKEN -e JIRA_DOMAIN -e PROJECT_KEY \
		$(PACKAGE_NAME):$(VERSION) $(ARGS)

check: lint test

.DEFAULT_GOAL := help
