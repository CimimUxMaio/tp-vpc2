"""Download and extract the project's trained models from Google Drive."""

import argparse
import os
from pathlib import Path
import zipfile


# Add one Google Drive ZIP share link for each trained model.
GOOGLE_DRIVE_URLS: list[str] = [
    "https://drive.google.com/file/d/1gJ9hS6mcaf1SXKSGbGBiPJiUFkF4K24A/view",
    "https://drive.google.com/file/d/1N94GzDY4oxlhaLizG8MJ7Wl4jK5FtAJZ/view",
    "https://drive.google.com/file/d/1juTv0ytpmZB3INimu6fExQ3gOVFgBSeq/view"
]

MODELS_DIRECTORY = Path(__file__).resolve().parent.parent / "models"


def download_and_extract_models() -> list[Path]:
    """Download each configured ZIP and extract it to a matching models/ folder."""
    if not GOOGLE_DRIVE_URLS:
        raise ValueError(
            "Set GOOGLE_DRIVE_URLS in tools/download_models.py to the Google Drive "
            "share links for the model ZIP files."
        )

    try:
        import gdown
    except ImportError as error:
        raise RuntimeError(
            "gdown is required. Install project dependencies with `uv sync`."
        ) from error

    MODELS_DIRECTORY.mkdir(parents=True, exist_ok=True)
    archive_paths: list[Path] = []
    for url in GOOGLE_DRIVE_URLS:
        downloaded_path = gdown.download(
            url=url,
            output=f"{MODELS_DIRECTORY}{os.sep}",
        )
        if downloaded_path is None:
            raise RuntimeError("Google Drive download failed.")

        archive_path = Path(downloaded_path)
        if not archive_path.is_file():
            raise RuntimeError("Google Drive download failed.")

        models_root = MODELS_DIRECTORY.resolve()
        extraction_directory = models_root / archive_path.stem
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
            raise ValueError(
                f"The downloaded file {archive_path.name} is not a valid ZIP archive."
            ) from error

        archive_paths.append(archive_path)

    return archive_paths


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Download and extract the trained models from Google Drive."
    )
    try:
        archive_paths = download_and_extract_models()
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))

    for archive_path in archive_paths:
        print(f"Model extracted in: {MODELS_DIRECTORY / archive_path.stem}")
        print(f"Downloaded archive: {archive_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
