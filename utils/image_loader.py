from io import BytesIO

import requests

try:
    from PIL import Image, ImageTk
except Exception:
    Image = None
    ImageTk = None


# Custom error for image download/processing issues.
class ImageLoadError(Exception):
    pass


def can_use_pillow():
    # Check if Pillow is available before image operations.
    return Image is not None and ImageTk is not None


def load_photoimage_from_url(url, max_size=220):
    """Download an image and return a Tkinter PhotoImage (requires Pillow)."""
    if not can_use_pillow():
        raise ImageLoadError("Pillow not installed. Run: pip install pillow")

    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        raise ImageLoadError(f"Failed to download image: {e}") from e

    img = Image.open(BytesIO(resp.content)).convert("RGBA")

    # Resize to fit max_size while keeping aspect ratio.
    w, h = img.size
    scale = min(max_size / max(w, h), 1.0)
    new_w, new_h = int(w * scale), int(h * scale)
    if (new_w, new_h) != (w, h):
        img = img.resize((new_w, new_h))

    return ImageTk.PhotoImage(img)
