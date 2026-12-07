.DEFAULT_GOAL := help

.PHONY: help setup tools.capturador tools.download_dataset tools.download_models tools.extract_frames

VIDEO ?=
INTERVAL ?= 100

##@ Setup
setup: ## Install and sync project dependencies
	uv sync

##@ Tools
tools.capturador: ## Launch the interactive video capturador
	uv run python tools/capturador.py

tools.download_dataset: ## Download and extract the Google Drive dataset
	uv run python tools/download_dataset.py

tools.download_models: ## Download and extract trained models from Google Drive
	uv run python tools/download_models.py

tools.extract_frames: ## Extract frames (VIDEO=path/to/video.mp4 [INTERVAL=100])
	@if [ -z "$(strip $(VIDEO))" ]; then \
		printf 'Error: VIDEO is required. Usage: make tools.extract_frames VIDEO=path/to/video.mp4 [INTERVAL=100]\n' >&2; \
		exit 2; \
	fi
	uv run python tools/extract_frames.py "$(VIDEO)" --interval "$(INTERVAL)"

##@ Help
help: ## Show available targets grouped by category
	@awk 'BEGIN {FS = ":.*##"; printf "Usage: make <target> [VARIABLE=value]\n"} \
		/^##@/ {printf "\n%s\n", substr($$0, 5); next} \
		/^[a-zA-Z0-9_.-]+:.*##/ {printf "  \033[36m%-24s\033[0m %s\n", $$1, $$2}' \
		$(MAKEFILE_LIST)
