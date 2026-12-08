"""Create a side-by-side segmentation comparison video for the saved models."""

import argparse
import math
from pathlib import Path
import sys
from typing import Any, TextIO

import cv2
import numpy as np


PROJECT_DIRECTORY = Path(__file__).resolve().parent.parent
MODELS_DIRECTORY = PROJECT_DIRECTORY / "models"
MODEL_WEIGHTS = {
    "target_seg": "target_seg/weights/best.pt",
    "segmentador_aoi": "segmentador_aoi/weights/best.pt",
    "target_seg_with_aoi": "target_seg_with_aoi/weights/best.pt",
}
INFERENCE_SIZE = 640


def extract_aoi_mask(
    prediction: Any,
    frame_shape: tuple[int, ...],
    cv2_module: Any = cv2,
) -> np.ndarray:
    """Return a boolean mask for semantic class 0, resized to the frame."""
    semantic_mask = getattr(prediction, "semantic_mask", None)
    if semantic_mask is None:
        raise RuntimeError("The AOI model returned no semantic mask.")

    class_map = semantic_mask.data.cpu().numpy()
    class_map = np.squeeze(class_map)
    if class_map.ndim != 2:
        raise RuntimeError(
            "The AOI model returned an invalid semantic mask "
            f"with shape {class_map.shape}."
        )

    aoi_mask = class_map == 0
    frame_height, frame_width = frame_shape[:2]
    if aoi_mask.shape != (frame_height, frame_width):
        aoi_mask = cv2_module.resize(
            aoi_mask.astype(np.uint8),
            (frame_width, frame_height),
            interpolation=cv2_module.INTER_NEAREST,
        ).astype(bool)
    return aoi_mask


def make_output_path(
    video_path: str | Path, working_directory: str | Path | None = None
) -> Path:
    """Choose a comparison output filename without overwriting an earlier run."""
    video_path = Path(video_path)
    working_directory = (
        Path.cwd() if working_directory is None else Path(working_directory)
    )
    base_name = f"{video_path.stem}_model_comparison"
    output_path = working_directory / f"{base_name}.mp4"
    suffix = 2
    while output_path.exists():
        output_path = working_directory / f"{base_name}_{suffix}.mp4"
        suffix += 1
    return output_path


def load_models(models_directory: str | Path = MODELS_DIRECTORY) -> dict[str, Any]:
    """Load the three saved YOLO models from their best checkpoints."""
    models_directory = Path(models_directory)
    weights_paths = {
        model_name: models_directory / relative_path
        for model_name, relative_path in MODEL_WEIGHTS.items()
    }
    missing_paths = [path for path in weights_paths.values() if not path.is_file()]
    if missing_paths:
        missing_list = "\n".join(f"  - {path}" for path in missing_paths)
        raise FileNotFoundError(
            "Model weights not found. Download/extract the models first:\n"
            f"{missing_list}"
        )

    try:
        from ultralytics import YOLO
    except ImportError as error:
        raise RuntimeError(
            "Ultralytics is required. Install project dependencies with `uv sync`."
        ) from error

    return {
        model_name: YOLO(str(weights_path))
        for model_name, weights_path in weights_paths.items()
    }


def _predict(model: Any, frame: np.ndarray) -> Any:
    predictions = model.predict(frame, imgsz=INFERENCE_SIZE, verbose=False)
    if not predictions:
        raise RuntimeError("A segmentation model returned no prediction.")
    return predictions[0]


def _to_numpy(value: Any) -> np.ndarray:
    if hasattr(value, "cpu"):
        value = value.cpu()
    if hasattr(value, "numpy"):
        value = value.numpy()
    return np.asarray(value)


def _class_name(names: Any, class_id: int) -> str:
    if isinstance(names, dict):
        return str(names.get(class_id, class_id))
    if names is not None and 0 <= class_id < len(names):
        return str(names[class_id])
    return str(class_id)


def _draw_instance_labels(prediction: Any, image: np.ndarray) -> np.ndarray:
    boxes = getattr(prediction, "boxes", None)
    masks = getattr(prediction, "masks", None)
    polygons = getattr(masks, "xy", None)
    if boxes is None or polygons is None or boxes.cls is None:
        return image

    class_ids = _to_numpy(boxes.cls).reshape(-1).astype(int)
    confidences = _to_numpy(boxes.conf).reshape(-1)
    names = getattr(prediction, "names", None)
    image_height, image_width = image.shape[:2]

    for polygon, class_id, confidence in zip(
        polygons, class_ids, confidences
    ):
        polygon = np.asarray(polygon, dtype=np.float32)
        if polygon.ndim != 2 or polygon.shape[0] == 0:
            continue

        moments = cv2.moments(polygon)
        if moments["m00"]:
            center_x = moments["m10"] / moments["m00"]
            center_y = moments["m01"] / moments["m00"]
        else:
            center_x, center_y = polygon.mean(axis=0)

        label = f"{_class_name(names, int(class_id))} {confidence:.2f}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.45
        thickness = 1
        (text_width, text_height), baseline = cv2.getTextSize(
            label, font, font_scale, thickness
        )
        origin_x = int(round(center_x - text_width / 2))
        origin_y = int(round(center_y + text_height / 2))
        origin_x = max(0, min(origin_x, max(image_width - text_width, 0)))
        origin_y = max(
            text_height,
            min(origin_y, max(image_height - baseline, text_height)),
        )
        origin = (origin_x, origin_y)
        cv2.putText(
            image,
            label,
            origin,
            font,
            font_scale,
            (0, 0, 0),
            thickness + 2,
            cv2.LINE_AA,
        )
        cv2.putText(
            image,
            label,
            origin,
            font,
            font_scale,
            (255, 255, 255),
            thickness,
            cv2.LINE_AA,
        )
    return image


def _annotated_frame(prediction: Any, expected_shape: tuple[int, ...]) -> np.ndarray:
    annotated = prediction.plot(boxes=False, labels=False, masks=True)
    if annotated.shape != expected_shape:
        raise RuntimeError(
            "A model returned an annotated frame with unexpected shape "
            f"{annotated.shape}; expected {expected_shape}."
        )
    return _draw_instance_labels(prediction, annotated)


def format_progress(current: int, total: int, width: int = 30) -> str:
    """Format a terminal progress bar, or a counter when total is unknown."""
    if total <= 0:
        return f"Processed {current} frame(s)"

    fraction = min(max(current / total, 0.0), 1.0)
    completed = round(width * fraction)
    bar = "=" * completed + " " * (width - completed)
    return f"[{bar}] {current}/{total} ({fraction * 100:5.1f}%)"


def process_video(
    video_path: str | Path,
    output_path: str | Path,
    models: dict[str, Any],
    cv2_module: Any = cv2,
    progress_stream: TextIO | None = None,
) -> int:
    """Infer and write synchronized left/right segmentation frames."""
    video_path = Path(video_path)
    output_path = Path(output_path)
    if output_path.exists():
        raise FileExistsError(f"Output video already exists: {output_path}")

    capture = cv2_module.VideoCapture(str(video_path))
    writer = None
    failed = False
    progress_started = False
    if progress_stream is None:
        progress_stream = sys.stderr
    try:
        if not capture.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        fps = float(capture.get(cv2_module.CAP_PROP_FPS))
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError(f"Could not read a valid frame rate from: {video_path}")
        reported_frame_count = float(
            capture.get(cv2_module.CAP_PROP_FRAME_COUNT)
        )
        total_frames = (
            int(reported_frame_count)
            if math.isfinite(reported_frame_count) and reported_frame_count > 0
            else 0
        )

        success, frame = capture.read()
        if not success or frame is None:
            raise ValueError(f"Video contains no readable frames: {video_path}")

        frame_height, frame_width = frame.shape[:2]
        # MP4 encoders commonly require an even frame height. Pad only the
        # composed output; inference and both panels retain source resolution.
        output_height = frame_height + frame_height % 2
        output_size = (frame_width * 2, output_height)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        writer = cv2_module.VideoWriter(
            str(output_path),
            cv2_module.VideoWriter_fourcc(*"mp4v"),
            fps,
            output_size,
        )
        if not writer.isOpened():
            raise OSError(f"Could not create output video: {output_path}")

        frame_count = 0
        while success and frame is not None:
            target_prediction = _predict(models["target_seg"], frame)
            aoi_prediction = _predict(models["segmentador_aoi"], frame)
            aoi_mask = extract_aoi_mask(
                aoi_prediction, frame.shape, cv2_module=cv2_module
            )
            masked_frame = frame * aoi_mask[..., np.newaxis]
            aoi_target_prediction = _predict(
                models["target_seg_with_aoi"], masked_frame
            )

            left_panel = _annotated_frame(target_prediction, frame.shape)
            right_panel = _annotated_frame(aoi_target_prediction, frame.shape)
            comparison = np.concatenate((left_panel, right_panel), axis=1)
            if output_height != frame_height:
                comparison = cv2_module.copyMakeBorder(
                    comparison,
                    0,
                    output_height - frame_height,
                    0,
                    0,
                    cv2_module.BORDER_CONSTANT,
                    value=(0, 0, 0),
                )
            writer.write(comparison)
            frame_count += 1
            progress_stream.write(
                f"\r{format_progress(frame_count, total_frames)}"
            )
            progress_stream.flush()
            progress_started = True
            success, frame = capture.read()

        if frame_count == 0:
            raise ValueError(f"Video contains no readable frames: {video_path}")
        return frame_count
    except Exception:
        failed = True
        raise
    finally:
        capture.release()
        if writer is not None:
            writer.release()
        if progress_started:
            progress_stream.write("\n")
            progress_stream.flush()
        # Release the encoder before removing its incomplete output file.
        if failed and output_path.exists():
            output_path.unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Create a synchronized side-by-side video comparing target "
            "segmentation with and without the AOI mask."
        )
    )
    parser.add_argument("video", type=Path, help="path to the input video")
    arguments = parser.parse_args(argv)

    if not arguments.video.is_file():
        parser.error(f"Video file does not exist: {arguments.video}")

    try:
        models = load_models()
        output_path = make_output_path(arguments.video, Path.cwd())
        frame_count = process_video(arguments.video, output_path, models)
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))

    print(f"Processed {frame_count} frame(s). Output video: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
