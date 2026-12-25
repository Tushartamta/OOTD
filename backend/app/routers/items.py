import logging
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import WardrobeItem
from app.schemas import WardrobeItemCreate, WardrobeItemOut, WardrobeItemUpdate
from app.services.image_pipeline import maybe_remove_background
from app.services.taggers import get_tagger

router = APIRouter(prefix="/items", tags=["items"])
logger = logging.getLogger("app.items")


def _to_out(item: WardrobeItem) -> WardrobeItemOut:
    image_url = f"/uploads/{item.image_path}" if item.image_path else None
    return WardrobeItemOut(
        id=item.id,
        image_url=image_url,
        type=item.type,
        slot=item.slot,
        color=item.color,
        pattern=item.pattern,
        formality=item.formality,
        warmth=item.warmth,
        in_laundry=item.in_laundry,
        notes=item.notes,
        last_worn_at=item.last_worn_at,
        created_at=item.created_at,
    )


@router.get("", response_model=list[WardrobeItemOut])
def list_items(db: Session = Depends(get_db)) -> list[WardrobeItemOut]:
    items = db.scalars(select(WardrobeItem).order_by(WardrobeItem.created_at.desc())).all()
    return [_to_out(i) for i in items]


@router.post("", response_model=WardrobeItemOut)
async def create_item(
    payload: WardrobeItemCreate,
    db: Session = Depends(get_db),
) -> WardrobeItemOut:
    item = WardrobeItem(
        type=payload.tags.type,
        slot=payload.tags.slot,
        color=payload.tags.color,
        pattern=payload.tags.pattern,
        formality=payload.tags.formality,
        warmth=payload.tags.warmth,
        in_laundry=payload.in_laundry,
        notes=payload.notes,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return _to_out(item)


@router.post("/upload", response_model=WardrobeItemOut)
async def upload_item(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> WardrobeItemOut:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Expected an image file")

    raw = await file.read()
    if len(raw) > 12 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be under 12 MB")

    settings = get_settings()
    tagger = get_tagger()
    tagger_name = type(tagger).__name__
    logger.info(
        "upload_start tagger=%s content_type=%s bytes=%s",
        tagger_name,
        file.content_type,
        len(raw),
    )

    processed = maybe_remove_background(raw)
    tag_started = time.perf_counter()
    try:
        tags = await tagger.tag_image(processed, file.content_type)
    except Exception as exc:
        tag_ms = (time.perf_counter() - tag_started) * 1000
        logger.exception(
            "upload_tag_failed tagger=%s duration_ms=%.1f error=%s",
            tagger_name,
            tag_ms,
            exc,
        )
        raise HTTPException(status_code=502, detail=f"Tagging failed: {exc}") from exc

    tag_ms = (time.perf_counter() - tag_started) * 1000
    logger.info(
        "upload_tagged tagger=%s duration_ms=%.1f slot=%s type=%s color=%s "
        "formality=%s warmth=%s",
        tagger_name,
        tag_ms,
        tags.slot,
        tags.type,
        tags.color,
        tags.formality,
        tags.warmth,
    )

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = ".png" if settings.enable_rembg else Path(file.filename or "item.jpg").suffix or ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    (upload_dir / filename).write_bytes(processed)

    item = WardrobeItem(
        image_path=filename,
        type=tags.type,
        slot=tags.slot,
        color=tags.color,
        pattern=tags.pattern,
        formality=tags.formality,
        warmth=tags.warmth,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    logger.info("upload_saved item_id=%s image=%s", item.id, filename)
    return _to_out(item)


@router.patch("/{item_id}", response_model=WardrobeItemOut)
def update_item(
    item_id: int,
    payload: WardrobeItemUpdate,
    db: Session = Depends(get_db),
) -> WardrobeItemOut:
    item = db.get(WardrobeItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    logger.info("item_updated item_id=%s fields=%s", item_id, list(data.keys()))
    return _to_out(item)


@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)) -> None:
    item = db.get(WardrobeItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.image_path:
        path = Path(get_settings().upload_dir) / item.image_path
        if path.exists():
            path.unlink()
    logger.info("item_deleted item_id=%s", item_id)
    db.delete(item)
    db.commit()