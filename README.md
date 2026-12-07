# tp-vpc2

## Quick start

Install [uv](https://docs.astral.sh/uv/) if you don't already have it, then
install the project dependencies:

```bash
make setup
```

Run `make` (or `make help`) to see the available targets grouped by category:

```text
Usage: make <target> [VARIABLE=value]

Setup
  setup                    Install and sync project dependencies

Tools
  tools.capturador         Launch the interactive video capturador
  tools.download_dataset   Download and extract the Google Drive dataset
  tools.download_models    Download and extract trained models from Google Drive
  tools.extract_frames     Extract frames (VIDEO=path/to/video.mp4 [INTERVAL=100])

Help
  help                     Show available targets grouped by category
```

## Available targets

| Target | Description |
| --- | --- |
| `make` or `make help` | Show the grouped target list (the default). |
| `make setup` | Install and sync dependencies with `uv sync`. |
| `make tools.capturador` | Launch the interactive video capturador. |
| `make tools.download_dataset` | Download and extract the configured Google Drive ZIP. |
| `make tools.download_models` | Download and extract the configured trained-model ZIPs. |
| `make tools.extract_frames VIDEO=path/to/video.mp4` | Save frames every 100 ms. |
| `make tools.extract_frames VIDEO=path/to/video.mp4 INTERVAL=250` | Save frames every 250 ms. |

The frame-extraction tool saves images in `datasets/<video name>/`. If that
directory already exists, it uses the next available numbered directory, such
as `datasets/<video name>_2/`, so existing frames aren't overwritten.

Before running `make tools.download_dataset`, set `GOOGLE_DRIVE_URL` in
`tools/download_dataset.py` to the ZIP's Google Drive share link. The ZIP is
saved in `datasets/` with its original filename, and its contents are extracted
to a matching directory (for example, `photos.zip` is extracted to
`datasets/photos/`).

Before running `make tools.download_models`, add one Google Drive ZIP share
link per trained model to `GOOGLE_DRIVE_URLS` in `tools/download_models.py`.
Each archive is saved in `models/` and extracted to a matching directory (for
example, `detector.zip` is extracted to `models/detector/`).
