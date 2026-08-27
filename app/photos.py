"""Local photo library: safe upload/storage, listing, deletion, and scanning."""
from __future__ import annotations

import io
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .image_analysis import compute_blur_score, compute_dhash, group_duplicates

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
DEFAULT_BLUR_THRESHOLD = 100.0
DEFAULT_HAMMING_THRESHOLD = 5

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class InvalidPhotoError(ValueError):
    """Raised for rejected uploads, unknown filenames, or unsafe paths."""


def sanitize_original_name(name: str) -> str:
    name = Path(name).name
    name = _SAFE_NAME_RE.sub("_", name).strip("._") or "photo"
    return name[:150]


@dataclass
class PhotoLibrary:
    root: Path

    def __post_init__(self) -> None:
        self.root = Path(self.root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def resolve(self, filename: str) -> Path:
        if not filename or "/" in filename or "\\" in filename or filename in {".", ".."}:
            raise InvalidPhotoError(f"Invalid filename: {filename}")
        candidate = (self.root / filename).resolve()
        if not candidate.is_relative_to(self.root):
            raise InvalidPhotoError(f"Invalid filename: {filename}")
        return candidate

    def list_filenames(self) -> list[str]:
        return sorted(
            p.name
            for p in self.root.iterdir()
            if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS
        )

    def save_upload(self, original_name: str, content: bytes) -> str:
        ext = Path(original_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise InvalidPhotoError(f"Tipo de arquivo não suportado: {ext or '(nenhum)'}")
        if len(content) > MAX_UPLOAD_BYTES:
            raise InvalidPhotoError("Arquivo muito grande")
        try:
            with Image.open(io.BytesIO(content)) as img:
                img.verify()
        except UnidentifiedImageError as exc:
            raise InvalidPhotoError("Arquivo não é uma imagem válida") from exc

        stored_name = f"{uuid.uuid4().hex}__{sanitize_original_name(original_name)}"
        self.resolve(stored_name).write_bytes(content)
        return stored_name

    def delete(self, filename: str) -> None:
        path = self.resolve(filename)
        if not path.is_file():
            raise InvalidPhotoError(f"Foto não encontrada: {filename}")
        path.unlink()

    def open_image(self, filename: str) -> Image.Image:
        return Image.open(self.resolve(filename))

    def scan(
        self,
        blur_threshold: float = DEFAULT_BLUR_THRESHOLD,
        hamming_threshold: int = DEFAULT_HAMMING_THRESHOLD,
    ) -> dict:
        blur_scores: dict[str, float] = {}
        dimensions: dict[str, tuple[int, int]] = {}
        hashes: dict[str, int] = {}

        for name in self.list_filenames():
            try:
                with self.open_image(name) as raw:
                    img = raw.convert("RGB")
            except (UnidentifiedImageError, OSError):
                continue
            dimensions[name] = img.size
            blur_scores[name] = compute_blur_score(img)
            hashes[name] = compute_dhash(img)

        groups = group_duplicates(hashes, threshold=hamming_threshold)
        group_of: dict[str, int] = {}
        best_of_group: dict[int, str] = {}
        for idx, members in enumerate(groups):
            best = max(members, key=lambda n: blur_scores[n])
            best_of_group[idx] = best
            for name in members:
                group_of[name] = idx

        photos = []
        for name, score in blur_scores.items():
            group_id = group_of.get(name)
            is_blurry = score < blur_threshold
            is_best = group_id is not None and best_of_group[group_id] == name
            width, height = dimensions[name]
            photos.append(
                {
                    "filename": name,
                    "width": width,
                    "height": height,
                    "blur_score": round(score, 2),
                    "is_blurry": is_blurry,
                    "duplicate_group": group_id,
                    "is_duplicate_best": is_best,
                    "recommended_delete": is_blurry or (group_id is not None and not is_best),
                }
            )
        photos.sort(key=lambda p: p["filename"])

        return {
            "blur_threshold": blur_threshold,
            "hamming_threshold": hamming_threshold,
            "photos": photos,
            "duplicate_groups": [
                {"group_id": idx, "filenames": sorted(members), "best": best_of_group[idx]}
                for idx, members in enumerate(groups)
            ],
        }
