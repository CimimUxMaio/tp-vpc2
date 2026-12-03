# tp-vpc2

Install dependencies:
```bash
uv sync
```

Frame Extraction Tool (saves a frame every 100 ms of video into `datasets/<video name>/`):
```bash
uv run python tools/extract_frames.py video.mp4
uv run python tools/extract_frames.py video.mp4 --interval 250   # every 250 ms
```
If `datasets/<video name>/` already exists, frames go to `<video name>_2`, `_3`, and so on.
