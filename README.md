# TP VPC2: segmentación de pozos

Repositorio de experimentación con visión por computadora para segmentar pozos y
otros elementos viales en imágenes y videos. El trabajo explora modelos YOLO de
segmentación y compara el modelo de objetivos con y sin una máscara de área de
interés (AOI) para limitar el análisis a la calzada.

## Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| `datasets/` | Datasets en formato YOLO, archivos comprimidos y datos generados por las herramientas. |
| `models/` | Pesos y resultados de entrenamiento descargados o generados. |
| `notebooks/main.ipynb` | Análisis exploratorio del dataset, evaluación de modelos, comparación con AOI y visualización de predicciones y métricas. |
| `notebooks/entrenamientos.ipynb` | Entrenamiento de los modelos YOLO; está pensado para ejecutarse en Google Colab con GPU. |
| `notebooks/utils.py` | Funciones auxiliares para cargar modelos, consultar métricas, graficar la evolución del entrenamiento y visualizar predicciones. |
| `notebooks/demo_examples/` | Imágenes de ejemplo para demostraciones. |
| `tools/` | Utilidades para descargar datos y modelos, capturar y extraer cuadros de videos y comparar modelos. |
| `Makefile` | Objetivos para configurar el entorno y ejecutar las herramientas. |
| `pyproject.toml`, `uv.lock` | Dependencias y versiones del entorno Python. |

### Notebooks

- **`main.ipynb`**: explora la distribución de clases, evalúa los modelos de
  segmentación, construye y evalúa el dataset con máscara AOI y compara sus
  resultados, incluyendo un análisis específico de la clase *Pozo*.
- **`entrenamientos.ipynb`**: contiene las rutinas de entrenamiento y guardado
  de resultados. Está preparado para Google Colab y utiliza los archivos del
  dataset y una GPU disponibles en ese entorno.

## Inicio rápido

Se necesita [uv](https://docs.astral.sh/uv/), conexión a internet y acceso a los
archivos compartidos en Google Drive. El objetivo `setup` sincroniza las
dependencias y descarga el dataset y los modelos configurados; puede consumir
espacio en disco y tardar según el tamaño de los archivos y la conexión.

```bash
make setup
```

Consulta los objetivos disponibles con:

```bash
make
# o
make help
```

Para abrir los notebooks:

```bash
uv run jupyter lab notebooks/
```

## Objetivos del Makefile

| Objetivo | Descripción |
| --- | --- |
| `make` o `make help` | Muestra los objetivos disponibles, agrupados por categoría. |
| `make setup` | Instala/sincroniza dependencias y descarga dataset y modelos. |
| `make tools.download_dataset` | Descarga y extrae el dataset configurado desde Google Drive. |
| `make tools.download_models` | Descarga y extrae los modelos configurados desde Google Drive. |
| `make tools.capturador` | Abre el reproductor interactivo para navegar videos y guardar capturas manuales o automáticas. |
| `make tools.extract_frames VIDEO=ruta/al/video.mp4` | Extrae cuadros cada 100 ms de tiempo del video. |
| `make tools.extract_frames VIDEO=ruta/al/video.mp4 INTERVAL=250` | Extrae cuadros cada 250 ms de tiempo del video. |
| `make tools.compare_video_models VIDEO=ruta/al/video.mp4` | Genera un video sincronizado que compara la segmentación de objetivos con y sin máscara AOI. |

El video de comparación se guarda en el directorio actual como
`<nombre-del-video>_model_comparison.mp4`. Si ya existe, se utiliza un sufijo
numérico para no sobrescribirlo. Muestra las máscaras y las etiquetas de clase
con su confianza, sin cajas delimitadoras, e informa el progreso durante el
procesamiento.

La herramienta de extracción guarda imágenes en `datasets/<nombre-del-video>/`.
Si esa carpeta ya existe, crea otra con sufijo numérico (por ejemplo,
`datasets/<nombre-del-video>_2/`) para conservar los cuadros anteriores.

Las URLs de Google Drive utilizadas por los objetivos de descarga están
configuradas en `tools/download_dataset.py` y `tools/download_models.py`. Si se
quieren utilizar otros archivos, actualiza allí `GOOGLE_DRIVE_URL` o
`GOOGLE_DRIVE_URLS`, respectivamente.
