# Model Metrics Comparison Design

## Goal

Add a reusable function in `notebooks/eda.ipynb` that visually compares the
`target_model` and `target_model_with_aoi` training runs without rerunning
validation.

## Data and behavior

The function reads the two runs' `results.csv` files from the existing
`models/<run-name>/` directories. It validates that the expected columns exist
and that epoch and metric values are numeric, raising a clear error if a file
or required data is missing.

## Visualization

Create one figure with two panels:

1. Mask mAP50 and mask mAP50-95 over epochs for both runs, using consistent
   styles and labels so model and metric are distinguishable.
2. Grouped bars for the final recorded epoch's box and mask mAP50,
   mAP50-95, precision, and recall values.

Use the run names as plot labels, show exact values on the summary bars, and
return the figure and axes for further notebook use. Include a call comparing
`target_seg` with `target_seg_with_aoi`.

## Scope and validation

Only add a notebook cell; do not alter model training, validation, or the
existing utilities. Validate notebook JSON and the new cell's syntax without
executing model inference or training.
