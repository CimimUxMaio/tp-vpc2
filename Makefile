.DEFAULT_GOAL := help

.PHONY: help setup tools.capturador tools.download_dataset tools.download_models \
	tools.extract_frames tools.compare_video_models

VIDEO ?=
INTERVAL ?= 100

##@ Setup
setup: ## Instalar dependencias y descargar dataset y modelos
	uv sync
	uv run python tools/download_dataset.py
	uv run python tools/download_models.py

##@ Tools
tools.capturador: ## Abrir el reproductor interactivo para capturar videos
	uv run python tools/capturador.py

tools.download_dataset: ## Descargar y extraer el dataset de Google Drive
	uv run python tools/download_dataset.py

tools.download_models: ## Descargar y extraer modelos entrenados de Google Drive
	uv run python tools/download_models.py

tools.extract_frames: ## Extraer cuadros (VIDEO=ruta/al/video.mp4 [INTERVAL=100])
	@if [ -z "$(strip $(VIDEO))" ]; then \
		printf 'Error: VIDEO es obligatorio. Uso: make tools.extract_frames VIDEO=ruta/al/video.mp4 [INTERVAL=100]\n' >&2; \
		exit 2; \
	fi
	uv run python tools/extract_frames.py "$(VIDEO)" --interval "$(INTERVAL)"

tools.compare_video_models: ## Comparar modelos en un video (VIDEO=ruta/al/video.mp4)
	@if [ -z "$(strip $(VIDEO))" ]; then \
		printf 'Error: VIDEO es obligatorio. Uso: make tools.compare_video_models VIDEO=ruta/al/video.mp4\n' >&2; \
		exit 2; \
	fi
	uv run python tools/compare_video_models.py "$(VIDEO)"

##@ Help
help: ## Mostrar objetivos disponibles, agrupados por categoría
	@awk 'BEGIN {FS = ":.*##"; printf "Uso: make <objetivo> [VARIABLE=valor]\n"} \
		/^##@/ {printf "\n%s\n", substr($$0, 5); next} \
		/^[a-zA-Z0-9_.-]+:.*##/ {printf "  \033[36m%-24s\033[0m %s\n", $$1, $$2}' \
		$(MAKEFILE_LIST)
