from io import BytesIO

from PIL import ImageCms


def standardize(image):
    """Convert an image's embedded ICC color space to our RGB working space."""
    embedded = image.info.get("icc_profile")
    if not embedded:
        return image.convert("RGBA")
    has_alpha = "A" in image.getbands() or "transparency" in image.info
    alpha = image.convert("RGBA").getchannel("A") if has_alpha else None
    source = ImageCms.ImageCmsProfile(BytesIO(embedded))
    mode = source.profile.xcolor_space.strip()
    color = image.convert(
        {"RGB": "RGB", "CMYK": "CMYK", "GRAY": "L"}.get(mode, image.mode)
    )
    converted = ImageCms.profileToProfile(
        color, source, ImageCms.createProfile("sRGB"), outputMode="RGB"
    )
    result = converted.convert("RGBA")
    if alpha is not None:
        result.putalpha(alpha)
    return result


def output_profile(path, extension):
    target = ImageCms.getOpenProfile(str(path))
    wide = target.profile.xcolor_space.strip()
    modes = {"RGB": "RGB", "GRAY": "L", "CMYK": "CMYK"}
    if (
        wide not in modes
        or extension in {".bmp", ".webp"}
        or (wide == "CMYK" and extension not in {".jpeg", ".jpg", ".tif", ".tiff"})
    ):
        raise ValueError(
            "This ICC color space is incompatible with the output format / 色彩空间与格式不兼容"
        )
    return target, modes[wide]


def convert_output(
    image, target, intent=ImageCms.Intent.RELATIVE_COLORIMETRIC, black_point=False
):
    profile, mode = target
    alpha = image.getchannel("A") if image.mode == "RGBA" else None
    if alpha is not None and mode == "CMYK":
        if alpha.getextrema()[0] != 255:
            from PIL import Image

            background = Image.new("RGB", image.size, "white")
            background.paste(image.convert("RGB"), mask=alpha)
            image = background
        alpha = None
    converted = ImageCms.profileToProfile(
        image.convert("RGB"),
        ImageCms.createProfile("sRGB"),
        profile,
        renderingIntent=intent,
        flags=ImageCms.Flags.BLACKPOINTCOMPENSATION if black_point else 0,
        outputMode=mode,
    )
    if alpha is not None and mode in {"RGB", "L"}:
        converted.putalpha(alpha)
    return converted, profile.tobytes()


def soft_proof(
    image,
    profile,
    intent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
    black_point=False,
    gamut=False,
):
    display = ImageCms.createProfile("sRGB")
    target = ImageCms.getOpenProfile(str(profile))
    flags = ImageCms.Flags.SOFTPROOFING
    if black_point:
        flags |= ImageCms.Flags.BLACKPOINTCOMPENSATION
    if gamut:
        flags |= ImageCms.Flags.GAMUTCHECK
    transform = ImageCms.buildProofTransform(
        display,
        display,
        target,
        "RGB",
        "RGB",
        renderingIntent=intent,
        proofRenderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
        flags=flags,
    )
    return ImageCms.applyTransform(image.convert("RGB"), transform)


def add_pdf_output_intent(document, path):
    """Declare the intended press condition without changing any source colorants."""
    from pathlib import Path

    import pymupdf as pdf

    source = Path(path)
    if source.stat().st_size > 64 * 1024**2:
        raise ValueError("ICC profile exceeds 64 MiB / ICC 配置超出 64 MiB")
    profile = ImageCms.getOpenProfile(str(source))
    mode = profile.profile.xcolor_space.strip()
    channels = {"RGB": 3, "CMYK": 4, "GRAY": 1}
    if mode not in channels:
        raise ValueError(
            "PDF output requires RGB, CMYK or gray ICC / PDF 输出意图需要 RGB、CMYK 或灰度 ICC"
        )
    description = ImageCms.getProfileDescription(profile).strip() or source.stem
    stream = document.get_new_xref()
    document.update_object(stream, f"<< /N {channels[mode]} >>")
    document.update_stream(stream, profile.tobytes())
    intent = document.get_new_xref()
    # /S identifies the print output-intent dialect. It does not assert PDF/X conformance.
    document.update_object(
        intent,
        f"<< /Type /OutputIntent /S /GTS_PDFX "
        f"/OutputConditionIdentifier {pdf.get_pdf_str(description)} "
        f"/Info {pdf.get_pdf_str(description)} /DestOutputProfile {stream} 0 R >>",
    )
    document.xref_set_key(document.pdf_catalog(), "OutputIntents", f"[{intent} 0 R]")
