"""Save a frame of a video every N milliseconds into the project's datasets directory."""

import argparse
from pathlib import Path
from typing import Any

DEFAULT_INTERVAL_MS = 100


def create_output_directory(video_path: str | Path, datasets_directory: str | Path) -> Path:
    """Create a new output directory named after the video's file stem.

    If that directory already exists, a numbered one (``stem_2``, ``stem_3``...)
    is created instead, so earlier frames are never overwritten.
    """
    video_path = Path(video_path)
    datasets_directory = Path(datasets_directory)
    output_directory = datasets_directory / video_path.stem
    suffix = 2
    while output_directory.exists():
        output_directory = datasets_directory / f"{video_path.stem}_{suffix}"
        suffix += 1
    output_directory.mkdir(parents=True)
    return output_directory


def extract_frames(
    video_path: str | Path,
    datasets_directory: str | Path,
    interval_ms: float = DEFAULT_INTERVAL_MS,
    cv2_module: Any | None = None,
) -> tuple[Path, int]:
    """Save one frame of ``video_path`` every ``interval_ms`` of video time.

    The first frame (t = 0) is always saved; after that, the first frame at or
    past each multiple of ``interval_ms``. Returns the output directory and how
    many frames were saved.
    """
    if interval_ms <= 0:
        raise ValueError("The interval must be greater than 0 ms.")

    video_path = Path(video_path)
    if not video_path.is_file():
        raise FileNotFoundError(f"Video file does not exist: {video_path}")

    if cv2_module is None:
        try:
            import cv2 as cv2_module
        except ImportError as error:
            raise RuntimeError(
                "OpenCV is required. Install project dependencies with `uv sync`."
            ) from error

    capture = cv2_module.VideoCapture(str(video_path))
    try:
        if not capture.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        fps = capture.get(cv2_module.CAP_PROP_FPS)
        if fps <= 0:
            raise ValueError(f"Could not read the frame rate of: {video_path}")

        output_directory = create_output_directory(video_path, datasets_directory)
        frame_index = 0
        next_capture_ms = 0.0
        saved_frame_count = 0

        while True:
            success, frame = capture.read()
            if not success:
                break

            timestamp_ms = frame_index * 1000 / fps
            if timestamp_ms >= next_capture_ms:
                saved_frame_count += 1
                frame_path = output_directory / f"{saved_frame_count}.png"
                if not cv2_module.imwrite(str(frame_path), frame):
                    raise OSError(f"Could not save frame: {frame_path}")
                while next_capture_ms <= timestamp_ms:
                    next_capture_ms += interval_ms

            frame_index += 1

        return output_directory, saved_frame_count
    finally:
        capture.release()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Save a frame of a video every N milliseconds."
    )
    parser.add_argument("video", type=Path, help="path to the video file")
    parser.add_argument(
        "--interval",
        type=float,
        default=DEFAULT_INTERVAL_MS,
        metavar="MS",
        help=f"milliseconds of video between saved frames (default: {DEFAULT_INTERVAL_MS})",
    )
    arguments = parser.parse_args()

    datasets_directory = Path(__file__).resolve().parent.parent / "datasets"
    try:
        output_directory, saved = extract_frames(
            arguments.video, datasets_directory, arguments.interval
        )
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))

    print(f"{saved} frame(s) saved in: {output_directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
