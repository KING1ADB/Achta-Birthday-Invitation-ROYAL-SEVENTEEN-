"""Safe image upload handling for the optional celebrant portrait."""

from __future__ import annotations

import io
import secrets
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.errors import AppError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_DIMENSION = 1200


def save_portrait(content: bytes, uploads_dir: Path, max_bytes: int) -> str:
    if not content:
        raise AppError(422, "empty_upload", "Please choose an image file to upload.")
    if len(content) > max_bytes:
        raise AppError(413, "file_too_large", f"Portrait image must be under {max_bytes // (1024 * 1024)} MB.")
    try:
        img = Image.open(io.BytesIO(content))
        if img.format not in ALLOWED_FORMATS:
            raise AppError(422, "invalid_image", "Only JPEG, PNG or WebP images are supported.")
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        img.thumbnail((MAX_DIMENSION, MAX_DIMENSION), Image.Resampling.LANCZOS)
    except AppError:
        raise
    except (UnidentifiedImageError, Exception) as exc:
        raise AppError(422, "invalid_image", "The uploaded file is not a valid image.") from exc

    uploads_dir.mkdir(parents=True, exist_ok=True)
    filename = f"portrait_{secrets.token_hex(8)}.webp"
    target = uploads_dir / filename
    # Re-encoding strips EXIF metadata and any trailing payloads.
    img.save(target, format="WEBP", quality=86, method=6)
    return filename


def delete_portrait_file(filename: str | None, uploads_dir: Path) -> None:
    if not filename:
        return
    p = (uploads_dir / filename).resolve()
    try:
        p.relative_to(uploads_dir.resolve())
    except ValueError:
        return
    p.unlink(missing_ok=True)
