"""Image validation and filename hygiene for customer uploads."""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from PIL import Image, UnidentifiedImageError

ALLOWED_MEDIA_TYPES: dict[str, str] = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}

_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._ -]")


class PhotoValidationError(ValueError):
    """Raised when an upload is not an acceptable damage photo."""


def size_limit_text(max_bytes: int) -> str:
    """Describe an upload limit in the largest whole unit."""

    if max_bytes >= 1024 * 1024:
        return f"{max_bytes // (1024 * 1024)} MB"
    return f"{max_bytes // 1024} KB"


def validate_image(data: bytes) -> str:
    """Return the verified media type for a decodable JPEG, PNG or WebP image."""

    if not data:
        raise PhotoValidationError("The uploaded file is empty.")
    try:
        with Image.open(BytesIO(data)) as image:
            image_format = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise PhotoValidationError("The uploaded file is not a readable image.") from exc

    media_type = ALLOWED_MEDIA_TYPES.get(image_format or "")
    if media_type is None:
        raise PhotoValidationError("Use a JPEG, PNG or WebP image.")
    return media_type


def safe_filename(name: str | None) -> str:
    """Reduce a browser filename to a safe, short display name."""

    if not name:
        return "damage-photo"
    base = Path(name.replace("\\", "/")).name
    cleaned = _UNSAFE_FILENAME_CHARS.sub("", base).strip(" .")
    return cleaned[:120] or "damage-photo"
