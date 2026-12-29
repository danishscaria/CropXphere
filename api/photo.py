"""Turns an uploaded file into plain pixels, or explains why it can't."""
import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 60_000_000  # a small file can still unpack into a picture that fills the memory


class PhotoError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def read_photo(data: bytes) -> np.ndarray:
    """Returns the photo as height x width x 3 RGB numbers. Location and other hidden data are left behind."""
    if len(data) > MAX_BYTES:
        raise PhotoError(413, "file_too_large", "The photo is over 8 MB")
    if not data:
        raise PhotoError(400, "invalid_image", "The file is empty")
    try:
        # The real contents decide the type, not the name or type the sender claims.
        img = Image.open(io.BytesIO(data))
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as e:
        raise PhotoError(400, "invalid_image", f"Not a readable picture: {e}")
    if img.format not in ("JPEG", "PNG"):
        raise PhotoError(415, "unsupported_type", f"{img.format} is not supported, only JPG and PNG")
    if img.width * img.height > MAX_PIXELS:
        raise PhotoError(413, "file_too_large", f"{img.width} x {img.height} pixels is too many")
    try:
        img = ImageOps.exif_transpose(img)  # turn sideways phone photos upright
        img = img.convert("RGBA")
        page = Image.new("RGBA", img.size, "white")  # see-through parts of a PNG become white
        page.alpha_composite(img)
        return np.asarray(page.convert("RGB"))
    except (OSError, ValueError, SyntaxError) as e:
        raise PhotoError(400, "invalid_image", f"The picture is damaged: {e}")
