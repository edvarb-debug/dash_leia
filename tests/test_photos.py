import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFilter

from app.main import app, get_library
from app.photos import PhotoLibrary


def sample_photo(size: int = 256, shift: int = 0) -> Image.Image:
    """A synthetic 'photo': flat background + two shapes, shiftable for variety."""
    img = Image.new("RGB", (size, size), color=(30, 60, 90))
    draw = ImageDraw.Draw(img)
    draw.ellipse([40 + shift, 40, 160 + shift, 160], fill=(220, 80, 60))
    draw.rectangle([120, 150, 220, 230], fill=(80, 200, 120))
    return img


def image_bytes(img: Image.Image, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture()
def library(tmp_path: Path) -> PhotoLibrary:
    return PhotoLibrary(tmp_path / "photos")


@pytest.fixture()
def client(library: PhotoLibrary):
    app.dependency_overrides[get_library] = lambda: library
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def upload(client: TestClient, name: str, content: bytes, content_type: str = "image/png") -> dict:
    response = client.post("/api/photos/upload", files=[("files", (name, content, content_type))])
    assert response.status_code == 200
    return response.json()


def test_empty_library_has_no_photos(client: TestClient):
    response = client.get("/api/photos")
    assert response.status_code == 200
    assert response.json() == {"photos": []}


def test_upload_valid_image_is_listed(client: TestClient):
    data = upload(client, "sharp.png", image_bytes(sample_photo()))
    assert len(data["saved"]) == 1
    assert not data["errors"]

    photos = client.get("/api/photos").json()["photos"]
    assert len(photos) == 1
    assert photos[0].endswith("__sharp.png")


def test_upload_rejects_non_image(client: TestClient):
    data = upload(client, "not_a_photo.png", b"this is not an image")
    assert data["saved"] == []
    assert len(data["errors"]) == 1


def test_upload_rejects_disallowed_extension(client: TestClient):
    response = client.post(
        "/api/photos/upload",
        files=[("files", ("virus.exe", b"whatever", "application/octet-stream"))],
    )
    data = response.json()
    assert data["saved"] == []
    assert len(data["errors"]) == 1


def test_scan_flags_blurry_photo(client: TestClient):
    sharp = sample_photo()
    blurry = sharp.filter(ImageFilter.GaussianBlur(radius=8))
    sharp_name = upload(client, "sharp.png", image_bytes(sharp))["saved"][0]
    blurry_name = upload(client, "blurry.png", image_bytes(blurry))["saved"][0]

    scan = client.get("/api/photos/scan").json()
    by_name = {p["filename"]: p for p in scan["photos"]}
    sharp_score = by_name[sharp_name]["blur_score"]
    blurry_score = by_name[blurry_name]["blur_score"]
    assert sharp_score > blurry_score

    midpoint = (sharp_score + blurry_score) / 2
    scan2 = client.get(f"/api/photos/scan?blur_threshold={midpoint}").json()
    by_name2 = {p["filename"]: p for p in scan2["photos"]}
    assert by_name2[sharp_name]["is_blurry"] is False
    assert by_name2[blurry_name]["is_blurry"] is True


def test_scan_groups_near_identical_photos_as_duplicates(client: TestClient):
    original = sample_photo()
    distinct = sample_photo(shift=80)

    a_name = upload(client, "a.png", image_bytes(original, fmt="PNG"))["saved"][0]
    b_name = upload(client, "b.jpg", image_bytes(original, fmt="JPEG"), "image/jpeg")["saved"][0]
    c_name = upload(client, "c.png", image_bytes(distinct, fmt="PNG"))["saved"][0]

    scan = client.get("/api/photos/scan").json()
    assert len(scan["duplicate_groups"]) == 1
    group = scan["duplicate_groups"][0]
    assert sorted(group["filenames"]) == sorted([a_name, b_name])
    assert c_name not in group["filenames"]

    by_name = {p["filename"]: p for p in scan["photos"]}
    assert by_name[c_name]["duplicate_group"] is None
    non_best = [n for n in (a_name, b_name) if not by_name[n]["is_duplicate_best"]]
    assert len(non_best) == 1
    assert by_name[non_best[0]]["recommended_delete"] is True


def test_delete_removes_photo(client: TestClient):
    filename = upload(client, "sharp.png", image_bytes(sample_photo()))["saved"][0]

    response = client.post("/api/photos/delete", json={"filenames": [filename]})
    assert response.status_code == 200
    result = response.json()
    assert result["deleted"] == [filename]
    assert result["errors"] == []
    assert client.get("/api/photos").json()["photos"] == []


def test_delete_unknown_photo_reports_error(client: TestClient):
    response = client.post("/api/photos/delete", json={"filenames": ["missing.png"]})
    data = response.json()
    assert data["deleted"] == []
    assert len(data["errors"]) == 1


def test_path_traversal_is_rejected_on_delete(client: TestClient, tmp_path: Path):
    outside = tmp_path / "outside.txt"
    outside.write_text("should survive")

    response = client.post("/api/photos/delete", json={"filenames": ["../outside.txt"]})
    data = response.json()
    assert data["deleted"] == []
    assert len(data["errors"]) == 1
    assert outside.exists()


def test_path_traversal_is_rejected_on_file_fetch(client: TestClient):
    response = client.get("/api/photos/..%2F..%2Fetc%2Fpasswd/file")
    assert response.status_code in (400, 404)
