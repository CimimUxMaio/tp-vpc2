"""Download and extract the project's dataset from Google Drive."""

import argparse
import os
from pathlib import Path
import zipfile


GOOGLE_DRIVE_URL = "https://drive.google.com/file/d/1naHew8-pI8lPdIshWhHqPHGhetOCh9mB/view"  # Paste the Google Drive ZIP share link here.
DATASETS_DIRECTORY = Path(__file__).resolve().parent.parent / "datasets"


def download_and_extract_dataset() -> Path:
    """Download the configured ZIP and extract it to a matching datasets/ folder."""
    if not GOOGLE_DRIVE_URL:
        raise ValueError(
            "Set GOOGLE_DRIVE_URL in tools/download_dataset.py to the Google Drive "
            "share link for the ZIP file."
        )

    try:
        import gdown
    except ImportError as error:
        raise RuntimeError(
            "gdown is required. Install project dependencies with `uv sync`."
        ) from error

    DATASETS_DIRECTORY.mkdir(parents=True, exist_ok=True)
    downloaded_path = gdown.download(
        url=GOOGLE_DRIVE_URL,
        output=f"{DATASETS_DIRECTORY}{os.sep}",
    )
    if downloaded_path is None:
        raise RuntimeError("Google Drive download failed.")

    archive_path = Path(downloaded_path)
    if not archive_path.is_file():
        raise RuntimeError("Google Drive download failed.")

    datasets_root = DATASETS_DIRECTORY.resolve()
    extraction_directory = datasets_root / archive_path.stem
    extraction_directory.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(archive_path) as archive:
            for member in archive.infolist():
                member_path = (extraction_directory / member.filename).resolve()
                if not member_path.is_relative_to(extraction_directory):
                    raise ValueError(
                        "ZIP contains a path outside its extraction directory: "
                        f"{member.filename}"
                    )
            archive.extractall(extraction_directory)
    except (OSError, zipfile.BadZipFile) as error:
        raise ValueError("The downloaded file is not a valid ZIP archive.") from error

    return archive_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download and extract the dataset from Google Drive."
    )
    try:
        archive_path = download_and_extract_dataset()
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))

    print(f"Dataset extracted in: {DATASETS_DIRECTORY / archive_path.stem}")
    print(f"Downloaded archive: {archive_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
