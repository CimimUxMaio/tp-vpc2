import cv2
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

from pathlib import Path
from ultralytics import YOLO
from PIL import Image



ROOT_DIRECTORY = Path.cwd().resolve()
if ROOT_DIRECTORY.name == "notebooks":
    ROOT_DIRECTORY = ROOT_DIRECTORY.parent


def import_model(model_name: str, use_last: bool = False) -> YOLO:
    """Load a downloaded YOLO run; best.pt by default, last.pt optionally."""
    weights_name = "last.pt" if use_last else "best.pt"
    weights_path = ROOT_DIRECTORY / "models" / model_name / "weights" / weights_name
    if not weights_path.is_file():
        raise FileNotFoundError(
            f"Model weights not found: {weights_path}. "
            "Check the model directory and selected weights."
        )
    return YOLO(weights_path)


def print_model_metrics(model_name: str, use_last: bool = False) -> None:
    """Print saved mask metrics for a model without re-evaluating it.

    Metrics stored in the selected checkpoint are preferred. If they are
    unavailable, ``last.pt`` uses the final row in ``results.csv`` and
    ``best.pt`` uses the row matching its recorded epoch.
    """
    weights_name = "last.pt" if use_last else "best.pt"
    model = import_model(model_name, use_last=use_last)
    checkpoint = getattr(model, "ckpt", None) or {}

    metric_columns = {
        "Mask mAP50": "metrics/mAP50(M)",
        "Mask mAP50-95": "metrics/mAP50-95(M)",
        "Mask precision": "metrics/precision(M)",
        "Mask recall": "metrics/recall(M)",
    }
    checkpoint_metrics = checkpoint.get("train_metrics") or {}
    normalized_checkpoint_metrics = {
        str(column).replace(" ", ""): value
        for column, value in checkpoint_metrics.items()
    }
    metrics = {}
    for label, column in metric_columns.items():
        value = pd.to_numeric(
            pd.Series([normalized_checkpoint_metrics.get(column)]),
            errors="coerce",
        ).iloc[0]
        if pd.notna(value):
            metrics[label] = float(value)

    if len(metrics) != len(metric_columns):
        results_path = ROOT_DIRECTORY / "models" / model_name / "results.csv"
        if not results_path.is_file():
            raise FileNotFoundError(f"Training results not found: {results_path}")

        results = pd.read_csv(results_path)
        normalized_columns = {
            str(column).replace(" ", ""): column for column in results.columns
        }
        source_columns = {
            label: normalized_columns.get(column)
            for label, column in metric_columns.items()
        }
        missing_columns = [
            column
            for label, column in metric_columns.items()
            if source_columns[label] is None
        ]
        if not use_last and "epoch" not in results.columns:
            missing_columns.insert(0, "epoch")
        if missing_columns:
            raise ValueError(
                "Training results missing required columns: "
                f"{', '.join(missing_columns)}"
            )
        if results.empty:
            raise ValueError(f"Training results contain no rows: {results_path}")

        if use_last:
            selected_row = results.iloc[-1]
        else:
            checkpoint_epoch = pd.to_numeric(
                pd.Series([checkpoint.get("epoch")]), errors="coerce"
            ).iloc[0]
            if pd.isna(checkpoint_epoch) or checkpoint_epoch < 0:
                raise ValueError(
                    f"Checkpoint {weights_name} has no saved metrics or usable epoch."
                )
            # Ultralytics stores checkpoint epochs as zero-based indices while
            # results.csv records epochs starting at 1.
            csv_epoch = pd.to_numeric(results["epoch"], errors="coerce")
            matching_rows = results.loc[csv_epoch == int(checkpoint_epoch) + 1]
            if matching_rows.empty:
                raise ValueError(
                    f"Checkpoint epoch {int(checkpoint_epoch)} not found in "
                    f"training results: {results_path}"
                )
            selected_row = matching_rows.iloc[-1]

        metrics = {}
        for label, source_column in source_columns.items():
            value = pd.to_numeric(
                pd.Series([selected_row[source_column]]), errors="coerce"
            ).iloc[0]
            if pd.isna(value):
                raise ValueError(
                    f"Training results contain no numeric value for "
                    f"{source_column}: {results_path}"
                )
            metrics[label] = float(value)

    label_width = max(map(len, metrics))
    print(f"Metrics for {model_name} ({weights_name}):")
    print(f"{'Metric':<{label_width}}  Score")
    print(f"{'-' * label_width}  -----")
    for label, value in metrics.items():
        print(f"{label:<{label_width}}  {value:.3f}")


def plot_training_evolution(model_name: str):
    """Plot segmentation loss and mask mAP evolution from a model's results.csv.

    The figure is displayed and returned with its loss and metric axes.
    """
    results_path = ROOT_DIRECTORY / "models" / model_name / "results.csv"
    if not results_path.is_file():
        raise FileNotFoundError(f"Training results not found: {results_path}")

    results = pd.read_csv(results_path)
    plotted_columns = (
        "train/seg_loss",
        "metrics/mAP50 (M)",
        "metrics/mAP50-95 (M)",
    )
    normalized_columns = {
        column.replace(" ", ""): column for column in results.columns
    }
    source_columns = {
        column: normalized_columns.get(column.replace(" ", ""))
        for column in plotted_columns
    }
    missing_columns = [
        column for column, source in source_columns.items() if source is None
    ]
    if "epoch" not in results.columns:
        missing_columns.insert(0, "epoch")
    if missing_columns:
        raise ValueError(
            f"Training results missing required columns: {', '.join(missing_columns)}"
        )

    epochs = pd.to_numeric(results["epoch"], errors="coerce")
    if epochs.isna().any():
        raise ValueError(
            f"The 'epoch' column must contain numeric values: {results_path}"
        )

    values = {
        column: pd.to_numeric(results[source_columns[column]], errors="coerce")
        for column in plotted_columns
    }
    empty_columns = [
        column for column, series in values.items() if not series.notna().any()
    ]
    if empty_columns:
        raise ValueError(
            "Training results contain no numeric values for: "
            f"{', '.join(empty_columns)}"
        )

    figure, loss_axis = plt.subplots(figsize=(10, 6))
    metrics_axis = loss_axis.twinx()
    loss_axis.plot(
        epochs,
        values["train/seg_loss"],
        label="train/seg_loss",
        color="tab:blue",
    )
    metrics_axis.plot(
        epochs,
        values["metrics/mAP50 (M)"],
        label="metrics/mAP50 (M)",
        color="tab:orange",
    )
    metrics_axis.plot(
        epochs,
        values["metrics/mAP50-95 (M)"],
        label="metrics/mAP50-95 (M)",
        color="tab:green",
    )
    loss_axis.set_xlabel("Epoch")
    loss_axis.set_ylabel("train/seg_loss", color="tab:blue")
    metrics_axis.set_ylabel("Mask mAP", color="tab:orange")
    loss_axis.set_title(f"Training evolution: {model_name}")
    loss_axis.grid(True)

    lines = loss_axis.get_lines() + metrics_axis.get_lines()
    loss_axis.legend(lines, [line.get_label() for line in lines])

    figure.tight_layout()
    plt.show()
    return figure, (loss_axis, metrics_axis)



def sample_predictions(model, *, dataset_root: Path, classes: list[int], seed: int = 42, conf: float = 0.25):
    image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}

    # Sample 9 images from the validation split (or use output_root for the AOI-masked dataset)
    eval_image_paths = [
        path for path in (dataset_root / "valid" / "images").glob("*")
        if path.suffix.lower() in image_exts
    ]
    sampled_paths = np.random.default_rng(seed).choice(
        eval_image_paths, size=min(9, len(eval_image_paths)), replace=False
    )

    fig, axes = plt.subplots(nrows=3, ncols=3, figsize=(15, 15))

    for ax, image_path in zip(axes.flat, sampled_paths):
        # Filter to your target classes [2, 3, 4, 5] just like in validation
        result = model.predict(
            str(image_path),
            classes=classes,
            conf=conf,
            verbose=False,
        )[0]

        # .plot() draws masks, class-specific colors, bounding boxes, and labels in BGR
        annotated_bgr = result.plot(boxes=True, masks=True, labels=True)
        annotated_rgb = cv2.cvtColor(annotated_bgr, cv2.COLOR_BGR2RGB)

        ax.imshow(annotated_rgb)
        #ax.set_title(image_path.name, fontsize=9)
        ax.axis("off")

    # Hide any unused subplots if fewer than 9 images were available
    for ax in axes.flat[len(sampled_paths):]:
        ax.axis("off")

    fig.tight_layout()
    plt.show()


class AOISegmentationPipeline:
    def __init__(self, aoi_model, target_model, aoi_class_id: int = 0, default_target_classes=None):
        self.aoi_model = aoi_model
        self.target_model = target_model
        self.aoi_class_id = aoi_class_id
        self.default_target_classes = default_target_classes

    def _load_bgr(self, source) -> np.ndarray:
        """Normalize a file path, PIL Image, or ndarray into a BGR uint8 NumPy array."""
        if isinstance(source, (str, Path)):
            image = cv2.imread(str(source), cv2.IMREAD_COLOR)
            if image is None:
                raise ValueError(f"Could not read image: {source}")
            return image
        if isinstance(source, Image.Image):
            return cv2.cvtColor(np.asarray(source.convert("RGB")), cv2.COLOR_RGB2BGR)
        if isinstance(source, np.ndarray):
            return source
        raise TypeError(f"Unsupported image type: {type(source)}")

    def _mask_bgr(self, image: np.ndarray) -> np.ndarray:
        """Run the AOI model on a BGR image and zero out pixels outside the predicted AOI."""
        prediction = self.aoi_model.predict(image, verbose=False)[0]

        if prediction.semantic_mask is None:
            aoi_mask = np.zeros(image.shape[:2], dtype=bool)
        else:
            semantic_mask = prediction.semantic_mask.data.cpu().numpy()
            aoi_mask = semantic_mask == self.aoi_class_id
            if aoi_mask.shape != image.shape[:2]:
                aoi_mask = cv2.resize(
                    aoi_mask.astype(np.uint8),
                    (image.shape[1], image.shape[0]),
                    interpolation=cv2.INTER_NEAREST,
                ).astype(bool)

        mask = aoi_mask if image.ndim == 2 else aoi_mask[..., np.newaxis]
        return image * mask

    def mask_image(self, source) -> np.ndarray:
        """Public helper to return the AOI-masked BGR image from any supported source."""
        return self._mask_bgr(self._load_bgr(source))

    def predict(self, source, return_masked: bool = False, **predict_kwargs):
        """
        Preprocess images with the AOI mask, run target_model.predict(), and restore
        the original unmasked images onto the returned Results objects.
        """
        if self.default_target_classes is not None and "classes" not in predict_kwargs:
            predict_kwargs["classes"] = self.default_target_classes

        is_batch = isinstance(source, (list, tuple))
        sources = list(source) if is_batch else [source]

        orig_images = [self._load_bgr(item) for item in sources]
        masked_images = [self._mask_bgr(img) for img in orig_images]

        target_input = masked_images if is_batch else masked_images[0]
        results = self.target_model.predict(target_input, **predict_kwargs)

        # Restore original image (and file path metadata if available) on each Results object
        for res, orig_img, src in zip(results, orig_images, sources):
            res.orig_img = orig_img
            if isinstance(src, (str, Path)):
                res.path = str(src)

        if return_masked:
            return results, (masked_images if is_batch else masked_images[0])

        return results
