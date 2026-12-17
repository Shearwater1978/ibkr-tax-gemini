# Docker shortcuts: no Python command has to be typed.
# Every target is a plain `docker compose` command (see README, "Docker").

COMPOSE ?= docker compose
APP_UID ?= $(shell id -u 2>/dev/null || echo 1000)
APP_GID ?= $(shell id -g 2>/dev/null || echo 1000)
export APP_UID APP_GID
RUN := $(COMPOSE) run --rm app
# Mounted folders must exist: otherwise Docker tries to create them as root,
# which fails with Colima and gives root-owned folders on Linux.
DIRS := "$${DATA_DIR:-./data}" "$${DB_DIR:-./db}" "$${OUTPUT_DIR:-./output}"

.DEFAULT_GOAL := help
.PHONY: help build dirs up down logs import report coverage dedupe dedupe-apply shell demo

help: ## Show the available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  make %-14s %s\n", $$1, $$2}'

build: ## Build the image
	$(COMPOSE) build

dirs:
	@mkdir -p $(DIRS)

up: dirs ## Start the portal at http://127.0.0.1:8000/
	$(COMPOSE) up -d
	@echo "Portal: http://127.0.0.1:$${PORT:-8000}/"

down: ## Stop the portal
	$(COMPOSE) down

logs: ## Follow the portal logs
	$(COMPOSE) logs -f

import: dirs ## Import the CSV statements from data/
	$(RUN) python main.py --import-data

demo: ## Record docs/demo.gif from the sample statements (needs Docker, ffmpeg, Node)
	cd gui && { test -d node_modules || npm install --no-audit --no-fund; } && npm run demo

report: dirs ## Write Excel and PDF reports: make report YEAR=2025
	@test -n "$(YEAR)" || { echo "Usage: make report YEAR=2025"; exit 2; }
	$(RUN) python main.py --target-year $(YEAR) --export-excel --export-pdf

coverage: dirs ## FIFO coverage: make coverage SALES=sales.json or SALE=AAPL:10:2025-12-31
	@test -n "$(SALES)$(SALE)" || { echo "Usage: make coverage SALES=sales.json or SALE=AAPL:10:2025-12-31"; exit 2; }
ifneq ($(SALES),)
	$(COMPOSE) run --rm -v "$(abspath $(SALES)):/tmp/planned_sales.json:ro" app python main.py --coverage-file /tmp/planned_sales.json
else
	$(RUN) python main.py --planned-sale $(SALE)
endif

dedupe: dirs ## List duplicate records (changes nothing)
	$(RUN) python tools/dedupe_transactions.py

dedupe-apply: dirs ## Delete the duplicate records listed by `make dedupe`
	$(RUN) python tools/dedupe_transactions.py --apply

shell: dirs ## Open a shell in the container
	$(RUN) bash
