from app.config import get_settings


def maybe_remove_background(image_bytes: bytes) -> bytes:
    if not get_settings().enable_rembg:
        return image_bytes
    try:
        from rembg import remove
    except ImportError as exc:
        raise RuntimeError("ENABLE_REMBG is true but rembg is not installed") from exc
    return remove(image_bytes)