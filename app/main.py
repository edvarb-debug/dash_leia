"""Dashboard Leia API: upload photos, scan for blur/duplicates, delete on request."""
from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .photos import DEFAULT_BLUR_THRESHOLD, DEFAULT_HAMMING_THRESHOLD, InvalidPhotoError, PhotoLibrary

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="Dashboard Leia")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_library = PhotoLibrary(BASE_DIR / "data" / "photos")


def get_library() -> PhotoLibrary:
    return _library


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/api/photos")
def list_photos(lib: PhotoLibrary = Depends(get_library)) -> dict:
    return {"photos": lib.list_filenames()}


@app.post("/api/photos/upload")
async def upload_photos(
    files: list[UploadFile] = File(...),
    lib: PhotoLibrary = Depends(get_library),
) -> dict:
    saved = []
    errors = []
    for upload in files:
        content = await upload.read()
        try:
            saved.append(lib.save_upload(upload.filename or "photo", content))
        except InvalidPhotoError as exc:
            errors.append({"filename": upload.filename, "error": str(exc)})
    return {"saved": saved, "errors": errors}


@app.get("/api/photos/{filename}/file")
def get_photo_file(filename: str, lib: PhotoLibrary = Depends(get_library)) -> FileResponse:
    try:
        path = lib.resolve(filename)
    except InvalidPhotoError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Foto não encontrada")
    return FileResponse(path)


@app.get("/api/photos/scan")
def scan_photos(
    blur_threshold: float = DEFAULT_BLUR_THRESHOLD,
    hamming_threshold: int = DEFAULT_HAMMING_THRESHOLD,
    lib: PhotoLibrary = Depends(get_library),
) -> dict:
    return lib.scan(blur_threshold=blur_threshold, hamming_threshold=hamming_threshold)


class DeleteRequest(BaseModel):
    filenames: list[str]


@app.post("/api/photos/delete")
def delete_photos(payload: DeleteRequest, lib: PhotoLibrary = Depends(get_library)) -> dict:
    deleted = []
    errors = []
    for filename in payload.filenames:
        try:
            lib.delete(filename)
            deleted.append(filename)
        except InvalidPhotoError as exc:
            errors.append({"filename": filename, "error": str(exc)})
    return {"deleted": deleted, "errors": errors}
