from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from ultralytics import YOLO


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


def plot_training_evolution(model_name: str):
    """Plot loss and metric evolution from a model run's results.csv.

    The figure is displayed and returned along with its axes.
    """
    results_path = ROOT_DIRECTORY / "models" / model_name / "results.csv"
    if not results_path.is_file():
        raise FileNotFoundError(f"Training results not found: {results_path}")

    results = pd.read_csv(results_path)
    if "epoch" not in results.columns:
        raise ValueError(
            f"Training results must contain an 'epoch' column: {results_path}"
        )

    epochs = pd.to_numeric(results["epoch"], errors="coerce")
    if epochs.isna().any():
        raise ValueError(f"The 'epoch' column must contain numeric values: {results_path}")

    loss_columns = [
        column
        for column in results.columns
        if column.lower().startswith(("train/", "val/")) and "loss" in column.lower()
    ]
    metric_columns = [
        column for column in results.columns if column.lower().startswith("metrics/")
    ]

    plotted_losses = {
        column: pd.to_numeric(results[column], errors="coerce")
        for column in loss_columns
    }
    plotted_metrics = {
        column: pd.to_numeric(results[column], errors="coerce")
        for column in metric_columns
    }
    plotted_losses = {
        column: values
        for column, values in plotted_losses.items()
        if values.notna().any()
    }
    plotted_metrics = {
        column: values
        for column, values in plotted_metrics.items()
        if values.notna().any()
    }

    if not plotted_losses or not plotted_metrics:
        raise ValueError(
            "Training results must contain numeric train/val loss columns and "
            f"numeric metrics columns: {results_path}"
        )

    figure, axes = plt.subplots(2, 1, figsize=(10, 8), sharex=True)
    for column, values in plotted_losses.items():
        axes[0].plot(epochs, values, label=column)
    axes[0].set_title("Training and validation losses")
    axes[0].set_ylabel("Loss")
    axes[0].grid(True)
    axes[0].legend()

    for column, values in plotted_metrics.items():
        axes[1].plot(epochs, values, label=column)
    axes[1].set_title("Metrics")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Value")
    axes[1].grid(True)
    axes[1].legend()

    figure.suptitle(f"Training evolution: {model_name}")
    figure.tight_layout()
    plt.show()
    return figure, axes
