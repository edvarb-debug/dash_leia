"""Blur scoring and perceptual-hash duplicate grouping for photo review.

Blur is estimated with the classic variance-of-Laplacian heuristic: a sharp
photo has lots of high-frequency edge energy, a blurry one doesn't. Images
are resized to a common max dimension first so the score is comparable
across photos of different resolutions.

Duplicates are found with a difference hash (dHash): two photos whose hashes
differ in only a few bits are near-identical (same shot, different
compression/crop/minor edit) and get grouped together.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

BLUR_RESIZE_MAX_DIM = 800
DHASH_SIZE = 8


def compute_blur_score(image: Image.Image) -> float:
    gray = image.convert("L")
    width, height = gray.size
    longest_side = max(width, height)
    if longest_side > BLUR_RESIZE_MAX_DIM:
        scale = BLUR_RESIZE_MAX_DIM / longest_side
        gray = gray.resize((max(1, round(width * scale)), max(1, round(height * scale))))
    edges = gray.filter(ImageFilter.FIND_EDGES)
    return float(np.asarray(edges, dtype=np.float64).var())


def compute_dhash(image: Image.Image, hash_size: int = DHASH_SIZE) -> int:
    gray = image.convert("L").resize((hash_size + 1, hash_size), Image.LANCZOS)
    pixels = np.asarray(gray, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    bits = 0
    for bit in diff.flatten():
        bits = (bits << 1) | int(bit)
    return bits


def hamming_distance(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def group_duplicates(hashes: dict[str, int], threshold: int) -> list[list[str]]:
    """Cluster filenames whose hashes are within `threshold` bits of each other."""
    names = list(hashes.keys())
    parent = {name: name for name in names}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: str, y: str) -> None:
        root_x, root_y = find(x), find(y)
        if root_x != root_y:
            parent[root_x] = root_y

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if hamming_distance(hashes[names[i]], hashes[names[j]]) <= threshold:
                union(names[i], names[j])

    groups: dict[str, list[str]] = {}
    for name in names:
        groups.setdefault(find(name), []).append(name)

    return [members for members in groups.values() if len(members) > 1]
