import math

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps

FILTERS = {
    "brightness": (0, 3, 1),
    "contrast": (0, 3, 1),
    "saturation": (0, 3, 1),
    "sharpness": (0, 3, 1),
    "gamma": (0.05, 10, 1),
    "exposure": (-4, 4, 0),
    "temperature": (-150, 150, 0),
    "blur": (0, 20, 1),
    "threshold": (-1, 255, 128),
    "red": (0, 3, 1),
    "green": (0, 3, 1),
    "blue": (0, 3, 1),
    **dict.fromkeys(
        (
            "gray",
            "invert",
            "trim",
            "denoise",
            "autocontrast",
            "cleanup",
            "adaptive",
            "ink",
            "deskew",
            "perspective",
        )
    ),
}


def filter_entries(entries):
    if not isinstance(entries, (list, tuple)) or len(entries) > 64:
        raise ValueError("Use up to 64 filters / 参数栈最多包含 64 项")
    for slot in entries:
        if not isinstance(slot, dict) or slot.get("operation") not in FILTERS:
            raise ValueError("Unknown image filter / 参数栈含未知处理项")
        name = slot["operation"]
        limits = FILTERS[name]
        value = slot.get("value", True)
        if limits and not (
            isinstance(value, (int, float))
            and math.isfinite(value)
            and limits[0] <= value <= limits[1]
        ):
            raise ValueError(f"Invalid filter value / 参数超出范围: {name}")
    return entries


def prepare(image, effects):
    for slot in filter_entries(effects.get("stack", ())):
        if slot.get("enabled", True):
            image = prepare(image, {slot["operation"]: slot.get("value", True)})
    if effects.get("deskew") or effects.get("perspective"):
        image = resample_scan(image, effects)
    image = image.convert("RGBA")
    alpha = image.getchannel("A")
    rgb = image.convert("RGB")
    if effects.get("trim"):
        against_white = Image.new("RGB", image.size, "white")
        against_white.paste(rgb, mask=alpha)
        box = ImageChops.difference(
            against_white, Image.new("RGB", image.size, "white")
        ).convert("L")
        box = box.point(lambda value: 255 if value > 18 else 0).getbbox()
        if box:
            rgb, alpha = rgb.crop(box), alpha.crop(box)
    for key, enhancer in (
        ("brightness", ImageEnhance.Brightness),
        ("contrast", ImageEnhance.Contrast),
        ("saturation", ImageEnhance.Color),
        ("sharpness", ImageEnhance.Sharpness),
    ):
        if effects.get(key, 1) != 1:
            rgb = enhancer(rgb).enhance(effects[key])
    if effects.get("autocontrast"):
        rgb = ImageOps.autocontrast(rgb, cutoff=1)
    exposure = effects.get("exposure", 0)
    warmth = effects.get("temperature", 0)
    channels = [effects.get(key, 1) for key in ("red", "green", "blue")]
    if exposure or warmth or channels != [1, 1, 1]:
        warm = (1 + warmth / 250, 1, 1 - warmth / 250)
        tables = [
            min(255, max(0, round(value * gain * temperature * 2**exposure)))
            for gain, temperature in zip(channels, warm)
            for value in range(256)
        ]
        rgb = rgb.point(tables)
    if effects.get("cleanup") or effects.get("adaptive"):
        gray = ImageOps.grayscale(rgb)
        radius = max(3, min(gray.size) / 55)
        if effects.get("cleanup"):
            # Standardize slow-changing illumination while keeping the text layer dark.
            background = gray.filter(ImageFilter.GaussianBlur(radius))
            background = ImageChops.add(background, Image.new("L", gray.size, 12))
            normalized = ImageChops.subtract(gray, background, scale=1, offset=245)
            gray = ImageOps.autocontrast(normalized)
        if effects.get("adaptive"):
            neighborhood = gray.filter(ImageFilter.GaussianBlur(radius))
            gray = ImageChops.subtract(gray, neighborhood, offset=128).point(
                lambda v: 255 if v >= 116 else 0
            )
        rgb = gray.convert("RGB")
    gamma = effects.get("gamma", 1)
    if gamma != 1:
        rgb = rgb.point(
            [round(255 * (value / 255) ** (1 / gamma)) for value in range(256)] * 3
        )
    if effects.get("blur"):
        rgb = rgb.filter(ImageFilter.GaussianBlur(effects["blur"]))
    if effects.get("denoise"):
        rgb = rgb.filter(ImageFilter.MedianFilter(3))
    if effects.get("invert"):
        rgb = ImageOps.invert(rgb)
    if effects.get("gray") or effects.get("ink") or effects.get("threshold", -1) >= 0:
        gray = ImageOps.grayscale(rgb)
        if effects.get("threshold", -1) >= 0:
            gray = gray.point(lambda x: 255 if x >= effects["threshold"] else 0)
        if effects.get("ink"):
            gray = gray.point(lambda x: x if x < 45 else round(100 + 155 * x / 255))
        rgb = gray.convert("RGB")
    rgb.putalpha(alpha)
    return rgb


def resample_scan(image, effects):
    try:
        import cv2
        import numpy as np
    except ImportError as error:
        raise ValueError("Install the vision extra / 请安装 vision 可选依赖") from error

    rgba = np.array(image.convert("RGBA"))
    h, w = rgba.shape[:2]
    if quad := effects.get("perspective"):
        points = np.float32(quad).reshape(4, 2) * np.float32([w - 1, h - 1])
        a, b, c, d = points
        width = max(1, round(max(np.linalg.norm(a - b), np.linalg.norm(d - c))))
        height = max(1, round(max(np.linalg.norm(a - d), np.linalg.norm(b - c))))
        target = np.float32(
            ((0, 0), (width - 1, 0), (width - 1, height - 1), (0, height - 1))
        )
        transform = cv2.getPerspectiveTransform(points, target)
        rgba = cv2.warpPerspective(
            rgba,
            transform,
            (width, height),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(255, 255, 255, 255),
        )
        h, w = rgba.shape[:2]
    if effects.get("deskew"):
        gray = cv2.cvtColor(rgba, cv2.COLOR_RGBA2GRAY)
        sample = (
            gray
            if max(w, h) < 1700
            else cv2.resize(gray, None, fx=1700 / max(w, h), fy=1700 / max(w, h))
        )
        edges = cv2.Canny(sample, 60, 160)
        lines = cv2.HoughLinesP(
            edges,
            1,
            np.pi / 720,
            45,
            minLineLength=max(sample.shape) // 10,
            maxLineGap=18,
        )
        if lines is not None:
            dx, dy = (lines[:, 0, 2:] - lines[:, 0, :2]).T
            axes = ((np.degrees(np.arctan2(dy, dx)) + 90) % 180) - 90
            axes = axes[np.abs(axes) <= 15]
            if len(axes) >= 3:
                angle = float(np.median(axes))
                matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
                rgba = cv2.warpAffine(
                    rgba,
                    matrix,
                    (w, h),
                    flags=cv2.INTER_CUBIC,
                    borderMode=cv2.BORDER_CONSTANT,
                    borderValue=(255, 255, 255, 255),
                )
    return Image.fromarray(rgba, "RGBA")


def face_crop(asset, ratio):
    try:
        import cv2
        import numpy as np
    except ImportError as error:
        raise ValueError("Install the vision extra / 请安装 vision 可选依赖") from error

    with Image.open(asset.path) as image:
        image.seek(asset.page)
        image = ImageOps.exif_transpose(image)
        if asset.rotation:
            image = image.rotate(-asset.rotation, expand=True)
        image.thumbnail((1200, 1200))
        gray = np.array(image.convert("L"))
    height, width = gray.shape
    data = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = data.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=6,
        minSize=(max(22, width // 15), max(22, height // 15)),
    )
    if len(faces) != 1:
        return None
    x, y, w, h = map(int, faces[0])
    crop_height = min(height, width / ratio, h / 0.44)
    crop_width = crop_height * ratio
    left = min(max(0, x + w / 2 - crop_width / 2), width - crop_width)
    top = min(max(0, y + h / 2 - crop_height * 0.44), height - crop_height)
    return (
        left / width,
        top / height,
        (left + crop_width) / width,
        (top + crop_height) / height,
    )
