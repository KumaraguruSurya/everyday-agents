"""Scan a photo of a letter, and hide personal details before any text goes to the AI.

Safety rules:
- The photo is read on our own server (Tesseract OCR). The photo itself never goes to the AI.
- The photo is handled in memory only and never saved.
- Personal details are replaced with placeholders BEFORE the text is sent to the AI.
"""

import io
import re

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024        # 5 MB is plenty for a phone photo of a letter
MAX_SIDE = 2500                    # shrink huge photos so OCR stays fast

# (pattern, placeholder). Order matters: emails first, so their digits aren't read as phone numbers.
REDACTIONS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
    (re.compile(r"\b[STFGM]\d{7}[A-Z]\b", re.IGNORECASE), "[NRIC/FIN]"),
    (re.compile(r"(?<!\d)(?:\+65[\s-]?)?[689]\d{3}[\s-]?\d{4}(?!\d)"), "[PHONE]"),
    (re.compile(r"(Singapore\s*)\d{6}\b", re.IGNORECASE), r"\1[POSTAL CODE]"),
]


def load_image(data: bytes) -> Image.Image:
    """Open an uploaded photo safely: check its size and that it really is an image."""
    if len(data) > MAX_BYTES:
        raise ValueError("The photo is too large (over 5 MB). Please take a smaller one.")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError):
        raise ValueError("That file isn't a photo we can read. Please use JPG or PNG.")
    image = ImageOps.exif_transpose(image)      # fix sideways phone photos
    image = image.convert("L")                  # greyscale reads better
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    return image


def image_to_text(image: Image.Image) -> str:
    """Read the text in the photo, on this server."""
    import pytesseract  # imported here so the rest of the app works without it

    return pytesseract.image_to_string(image).strip()


def redact(text: str) -> tuple[str, dict[str, int]]:
    """Replace personal details with placeholders. Returns the safe text and what was hidden."""
    hidden = {}
    for pattern, placeholder in REDACTIONS:
        text, count = pattern.subn(placeholder, text)
        if count:
            label = placeholder.strip("[]")
            hidden[label] = hidden.get(label, 0) + count
    return text, hidden
