"""Rigid scan alignment using local feature matching and physical output geometry."""

from __future__ import annotations

import math
from dataclasses import replace

from PIL import Image, ImageOps

from .model import Element, Page
from .render import rotated_box


def register_tiles(
    assets,
    sheet,
    *,
    dpi=300,
    max_side=1400,
    minimum_matches=12,
    max_error=3.0,
    check=lambda: None,
    progress=lambda _: None,
):
    try:
        import cv2
        import numpy as np
    except ImportError as error:
        raise ValueError(
            "Scan alignment requires the vision extra / 图像配准需要 vision 扩展"
        ) from error

    sources = [asset for asset in assets if asset is not None]
    if not 2 <= len(sources) <= 40 or any(asset.kind != "image" for asset in sources):
        raise ValueError("Choose 2–40 image tiles / 请选择 2 至 40 张图像分片")
    if not 1 <= dpi <= 2400 or minimum_matches < 8 or max_error <= 0:
        raise ValueError("Invalid registration settings / 配准设置无效")
    detector = cv2.ORB_create(nfeatures=3200, fastThreshold=10)
    descriptions = []
    for index, asset in enumerate(sources):
        check()
        with Image.open(asset.path) as im:
            im.seek(asset.page)
            current = ImageOps.exif_transpose(im)
            if asset.rotation:
                current = current.rotate(-asset.rotation, expand=True)
            original_w, original_h = current.size
            current.thumbnail((max_side, max_side))
            gray = np.array(current.convert("L"))
        points, descriptors = detector.detectAndCompute(gray, None)
        if descriptors is None or len(points) < minimum_matches:
            raise ValueError(
                f"Insufficient details for overlap / 重叠区域特征不足: {asset.label}"
            )
        descriptions.append(
            (points, descriptors, original_w, original_h, gray.shape[1], gray.shape[0])
        )
        progress((index + 1) * 35 // len(sources))

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    connected = {0: np.eye(3)}
    pending = set(range(1, len(sources)))
    pairs = {}
    while pending:
        check()
        candidates = []
        for target, world in connected.items():
            for source in sorted(pending):
                check()
                key = source, target
                if key not in pairs:
                    query, qdesc, *_ = descriptions[source]
                    train, tdesc, *_ = descriptions[target]
                    good = [
                        first
                        for pair in matcher.knnMatch(qdesc, tdesc, k=2)
                        if len(pair) == 2
                        for first, second in [pair]
                        if first.distance < 0.72 * second.distance
                    ]
                    pairs[key] = None
                    if len(good) >= minimum_matches:
                        a = np.float32([query[item.queryIdx].pt for item in good])
                        b = np.float32([train[item.trainIdx].pt for item in good])
                        affine, inliers = cv2.estimateAffinePartial2D(
                            a,
                            b,
                            method=cv2.RANSAC,
                            ransacReprojThreshold=max_error,
                            maxIters=3000,
                            confidence=0.995,
                        )
                        if affine is not None and inliers is not None:
                            kept = inliers.flatten().astype(bool)
                            count = int(kept.sum())
                            scale = float(np.linalg.norm(affine[:, 0]))
                            if (
                                count >= minimum_matches
                                and count >= len(good) * 0.55
                                and 0.25 <= scale <= 4
                            ):
                                footprint = np.ptp(a[kept], axis=0)
                                if min(footprint) >= 16:
                                    error = float(
                                        np.sqrt(
                                            np.mean(
                                                np.sum(
                                                    (
                                                        a[kept] @ affine[:, :2].T
                                                        + affine[:, 2]
                                                        - b[kept]
                                                    )
                                                    ** 2,
                                                    axis=1,
                                                )
                                            )
                                        )
                                    )
                                    pairs[key] = (
                                        count,
                                        error,
                                        np.vstack((affine, [0.0, 0.0, 1.0])),
                                    )
                if pairs[key] is not None:
                    count, error, placed = pairs[key]
                    candidates.append((count, -error, -source, world @ placed))
        if not candidates:
            names = ", ".join(sources[index].label for index in sorted(pending))
            raise ValueError(f"No reliable overlap / 找不到可靠重叠: {names}")
        count, error, index, matrix = max(candidates, key=lambda item: item[:3])
        index = -index
        connected[index] = matrix
        pending.remove(index)
        progress(35 + len(connected) * 65 // len(sources))

    original_w, sampled_w = descriptions[0][2], descriptions[0][4]
    mm_per_unit = original_w / sampled_w * 25.4 / dpi
    elements = []
    for index, asset in enumerate(sources):
        matrix = connected[index]
        scale = math.hypot(matrix[0, 0], matrix[1, 0])
        final_w = descriptions[index][4] * scale * mm_per_unit
        final_h = descriptions[index][5] * scale * mm_per_unit
        rotation = math.degrees(math.atan2(matrix[1, 0], matrix[0, 0]))
        elements.append(
            Element(
                "asset",
                float(matrix[0, 2]) * mm_per_unit,
                float(matrix[1, 2]) * mm_per_unit,
                final_w,
                final_h,
                asset=asset.id,
                pivot=(0, 0),
                rotation=rotation,
                fit="stretch",
            )
        )
    bounds = [rotated_box(item) for item in elements]
    left, top = min(p[0] for p in bounds), min(p[1] for p in bounds)
    right, bottom = (
        max(x + w for x, y, w, h in bounds),
        max(y + h for x, y, w, h in bounds),
    )
    if max(right - left, bottom - top) > 8000:
        raise ValueError("Aligned sheet exceeds 8000 mm / 配准纸张超过 8000 mm")
    return Page(
        right - left,
        bottom - top,
        (0, 0, 0, 0),
        sheet.background,
        dpi=dpi,
        name="Aligned scans",
        elements=[replace(e, x=e.x - left, y=e.y - top) for e in elements],
    )
