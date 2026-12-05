"""Saving uploaded photos safely.

Every upload is opened with Pillow and saved again as a fresh JPEG. This:
- refuses files that are not really images (even if renamed to .jpg),
- removes hidden EXIF data such as the GPS location where the photo was taken,
- shrinks huge phone photos so pages load fast and the database stays small.

The JPEG bytes are stored in the "photos" table (see models.Photo).
"""
import uuid
from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import delete
from sqlalchemy.orm import Session

import config
from models import Photo

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}
MAX_SIDE = 1280  # pixels
Image.MAX_IMAGE_PIXELS = 40_000_000  # refuse "decompression bomb" images


def save_image(db: Session, upload: UploadFile, folder: str) -> str:
    """Check and clean an uploaded image, add it to the session. Returns its key."""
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

    output = BytesIO()
    image.save(output, "JPEG", quality=82, optimize=True)
    key = f"{folder}/{uuid.uuid4().hex}.jpg"
    db.add(Photo(key=key, data=output.getvalue()))
    return key  # saved when the caller commits


def delete_image(db: Session, key: str | None) -> None:
    """Remove a photo. Takes effect when the caller commits."""
    if key:
        db.execute(delete(Photo).where(Photo.key == key))


def read_image(db: Session, key: str) -> bytes | None:
    photo = db.get(Photo, key)
    return photo.data if photo else None
