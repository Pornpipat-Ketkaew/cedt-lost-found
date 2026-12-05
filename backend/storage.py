"""Saving uploaded photos safely.

Every upload is opened with Pillow and saved again as a fresh JPEG. This:
- refuses files that are not really images (even if renamed to .jpg),
- removes hidden EXIF data such as the GPS location where the photo was taken,
- shrinks huge phone photos so pages load fast.
"""
import uuid
from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

import config

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}
MAX_SIDE = 1600  # pixels
Image.MAX_IMAGE_PIXELS = 40_000_000  # refuse "decompression bomb" images


def save_image(upload: UploadFile, folder: str) -> str:
    """Check, clean and store an uploaded image. Returns e.g. 'posts/3f2a....jpg'."""
    max_bytes = config.MAX_UPLOAD_MB * 1024 * 1024
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"Photo is too large (max {config.MAX_UPLOAD_MB} MB)")

    try:
        image = Image.open(BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "This file is not a valid image") from None
    if image.format not in ALLOWED_FORMATS:
        raise HTTPException(415, "Please upload a JPG, PNG, WEBP or GIF image")

    image = ImageOps.exif_transpose(image)  # keep phone photos the right way up
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    image = image.convert("RGB")

    relative_path = f"{folder}/{uuid.uuid4().hex}.jpg"
    target = config.UPLOAD_DIR / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, "JPEG", quality=85, optimize=True)
    return relative_path


def delete_image(relative_path: str | None) -> None:
    if relative_path:
        (config.UPLOAD_DIR / relative_path).unlink(missing_ok=True)
