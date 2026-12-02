"""Play a video and save selected frames into the project's datasets directory."""

import argparse
from pathlib import Path
from typing import Any


def create_output_directory(video_path: str | Path, datasets_directory: str | Path) -> Path:
    """Create a new output directory named after the video's file stem."""
    video_path = Path(video_path)
    output_directory = Path(datasets_directory) / video_path.stem
    output_directory.mkdir(parents=True, exist_ok=False)
    return output_directory


def extract_frames(
    video_path: str | Path,
    datasets_directory: str | Path,
    cv2_module: Any | None = None,
) -> Path:
    """Play ``video_path`` and save the displayed frame whenever Space is pressed."""
    video_path = Path(video_path)
    if not video_path.is_file():
        raise FileNotFoundError(f"Video file does not exist: {video_path}")

    if cv2_module is None:
        try:
            import cv2 as cv2_module
        except ImportError as error:
            raise RuntimeError(
                "OpenCV is required. Install project dependencies with "
                "`python -m pip install -e .`."
            ) from error

    capture = cv2_module.VideoCapture(str(video_path))
    window_name = video_path.name
    window_created = False

    try:
        if not capture.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        output_directory = create_output_directory(video_path, datasets_directory)
        cv2_module.namedWindow(window_name)
        window_created = True

        fps = capture.get(cv2_module.CAP_PROP_FPS)
        delay_ms = max(1, round(1000 / fps)) if fps > 0 else 33
        saved_frame_count = 0

        while True:
            success, frame = capture.read()
            if not success:
                break

            display_frame = frame.copy()
            status_text = f"Saved: {saved_frame_count}"
            cv2_module.putText(
                display_frame,
                status_text,
                (16, 36),
                cv2_module.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 0),
                4,
                cv2_module.LINE_AA,
            )
            cv2_module.putText(
                display_frame,
                status_text,
                (16, 36),
                cv2_module.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 255),
                1,
                cv2_module.LINE_AA,
            )
            cv2_module.imshow(window_name, display_frame)
            key = cv2_module.waitKey(delay_ms) & 0xFF

            try:
                window_is_visible = (
                    cv2_module.getWindowProperty(
                        window_name, cv2_module.WND_PROP_VISIBLE
                    )
                    > 0
                )
            except Exception:
                # Some OpenCV backends raise when the user has closed the window.
                break

            if not window_is_visible or key == 27:
                break

            if key == ord(" "):
                saved_frame_count += 1
                frame_path = output_directory / f"{saved_frame_count}.png"
                if not cv2_module.imwrite(str(frame_path), frame):
                    raise OSError(f"Could not save frame: {frame_path}")

        return output_directory
    finally:
        capture.release()
        if window_created:
            try:
                cv2_module.destroyWindow(window_name)
            except Exception:
                # The window may already have been closed by the user.
                pass


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Play a video and save frames with the Space bar."
    )
    parser.add_argument("video", type=Path, help="path to the video file")
    arguments = parser.parse_args()

    datasets_directory = Path(__file__).resolve().parent.parent / "datasets"
    try:
        output_directory = extract_frames(arguments.video, datasets_directory)
    except (FileExistsError, FileNotFoundError, OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))

    print(f"Frames saved in: {output_directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
