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
| `make tools.extract_frames VIDEO=path/to/video.mp4` | Save frames every 100 ms. |
| `make tools.extract_frames VIDEO=path/to/video.mp4 INTERVAL=250` | Save frames every 250 ms. |

The frame-extraction tool saves images in `datasets/<video name>/`. If that
directory already exists, it uses the next available numbered directory, such
as `datasets/<video name>_2/`, so existing frames aren't overwritten.
