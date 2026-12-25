from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, engine
from app.logging_setup import setup_logging
from app.request_logging import RequestLoggingMiddleware
from app.routers import items, outfits


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    Base.metadata.create_all(bind=engine)
    Path(get_settings().upload_dir).mkdir(parents=True, exist_ok=True)
    yield


settings = get_settings()

app = FastAPI(title="Relish API", version="0.1.0", lifespan=lifespan)

app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(items.router)
app.include_router(outfits.router)

upload_path = Path(settings.upload_dir)
if upload_path.exists():
    app.mount("/uploads", StaticFiles(directory=upload_path), name="uploads")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}