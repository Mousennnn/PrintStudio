from __future__ import annotations

import os
import re
import shutil
import subprocess
from importlib.util import find_spec
from pathlib import Path
from threading import RLock
from zipfile import ZipFile

import pymupdf as pdf
from PIL import Image

from .local_documents import document_html, svg_bytes
from .model import Asset, convert, uid
from .storage import archive_limits, extract_to_cache

# Serialize MuPDF entry points. GUI rendering and export share one background worker.
PDF_LOCK = RLock()
IMAGES = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".tiff",
    ".tif",
    ".webp",
    ".gif",
    ".heic",
    ".heif",
    ".avif",
    ".ico",
    ".apng",
}
OFFICE = {
    ".docx",
    ".doc",
    ".pptx",
    ".ppt",
    ".xlsx",
    ".xls",
    ".odt",
    ".ods",
    ".odp",
    ".rtf",
}
RAW = {".dng", ".cr2", ".cr3", ".nef", ".arw", ".orf", ".raf", ".rw2"}
SUPPORTED = (
    IMAGES
    | OFFICE
    | RAW
    | {
        ".pdf",
        ".svg",
        ".txt",
        ".html",
        ".htm",
        ".md",
        ".markdown",
        ".epub",
        ".zip",
        ".cbz",
    }
)


def conversion_capabilities():
    Image.init()
    return {
        "LibreOffice": office_engine(),
        "Microsoft Office COM": os.name == "nt" and find_spec("win32com") is not None,
        "HEIF": "HEIF" in Image.OPEN,
        "AVIF": "AVIF" in Image.OPEN,
        "RAW": find_spec("rawpy") is not None,
        "EPUB": True,
        "HTML / Markdown": True,
    }


try:
    from pillow_heif import register_heif_opener
except ImportError:
    pass
else:
    register_heif_opener()


class PasswordRequired(ValueError):
    pass


def natural(value):
    return [
        int(part) if part.isdigit() else part.casefold()
        for part in re.split(r"(\d+)", str(value))
    ]


def office_engine():
    candidates = [
        os.environ.get("PRINTSTUDIO_SOFFICE"),
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ]
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        if key in os.environ:
            candidates.append(
                str(Path(os.environ[key]) / "LibreOffice/program/soffice.exe")
            )
    return next(
        (
            str(Path(item).resolve())
            for item in candidates
            if item and Path(item).is_file()
        ),
        None,
    )


def office_pdf(path, directory):
    folder = Path(directory).resolve() / uid()
    folder.mkdir(parents=True)
    output = folder / (path.stem + ".pdf")
    executable = office_engine()
    if executable:
        result = subprocess.run(
            [
                executable,
                f"-env:UserInstallation={(folder / 'profile').as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(folder),
                str(path),
            ],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=180,
            check=False,
        )
        if output.is_file():
            return output
        raise ValueError(
            result.stderr.strip() or result.stdout.strip() or "Office conversion failed"
        )
    if os.name == "nt" and path.suffix.lower() in OFFICE - {".odt", ".ods", ".odp"}:
        try:
            return windows_office(path, output)
        except ImportError:
            pass
    raise ValueError(
        "Install LibreOffice or Microsoft Office with pywin32 / 请安装 LibreOffice 或 Office 与 pywin32"
    )


def windows_office(path, output):
    import pythoncom
    from win32com.client import DispatchEx

    suffix = path.suffix.lower()
    word = suffix in {".doc", ".docx", ".rtf"}
    excel = suffix in {".xls", ".xlsx"}
    program = "Word" if word else "Excel" if excel else "PowerPoint"
    pythoncom.CoInitialize()
    try:
        application = DispatchEx(f"{program}.Application")
        try:
            application.AutomationSecurity = 3
            if word:
                application.DisplayAlerts = 0
                document = application.Documents.Open(
                    str(path),
                    ConfirmConversions=False,
                    ReadOnly=True,
                    AddToRecentFiles=False,
                    Visible=False,
                )
            elif excel:
                application.DisplayAlerts = False
                document = application.Workbooks.Open(
                    str(path), UpdateLinks=0, ReadOnly=True, AddToMru=False
                )
            else:
                document = application.Presentations.Open(
                    str(path), ReadOnly=True, WithWindow=False
                )
            try:
                if word:
                    document.ExportAsFixedFormat(str(output), 17)
                elif excel:
                    document.ExportAsFixedFormat(0, str(output))
                else:
                    document.SaveAs(str(output), 32)
            finally:
                document.Close() if not excel else document.Close(False)
        finally:
            application.Quit()
    finally:
        pythoncom.CoUninitialize()
    return output


def text_pdf(path, directory):
    value = path.read_text(encoding="utf-8-sig", errors="replace")
    target = Path(directory) / f"{uid()}.pdf"
    with PDF_LOCK, pdf.open() as doc:
        lines = [
            line[i : i + 46]
            for line in value.splitlines() or [""]
            for i in range(0, max(1, len(line)), 46)
        ]
        for start in range(0, len(lines), 53):
            page = doc.new_page()
            page.insert_text(
                (40, 48),
                "\n".join(lines[start : start + 53]),
                fontname="china-s",
                fontsize=11,
                lineheight=1.25,
            )
        doc.save(target)
    return target


def inspect(
    source, cache, password=None, *, allow_archive=True, check=lambda: None
) -> list[Asset]:
    path = Path(source).resolve()
    cache = Path(cache).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    suffix, label = path.suffix.lower(), path.name
    if suffix in {".zip", ".cbz"} and allow_archive:
        with ZipFile(path) as archive:
            archive_limits(archive)
            members = sorted(
                (
                    entry.filename
                    for entry in archive.infolist()
                    if not entry.is_dir()
                    and Path(entry.filename).suffix.lower()
                    in SUPPORTED - {".zip", ".cbz"}
                ),
                key=natural,
            )
            records = []
            if not members:
                raise ValueError(
                    "Archive has no supported files / 压缩包内没有可导入文件"
                )
            for name in members:
                check()
                assets = inspect(
                    extract_to_cache(archive, name, cache, check=check),
                    cache,
                    password,
                    allow_archive=False,
                    check=check,
                )
                for asset in assets:
                    asset.label = f"{label} / {Path(name).name}" + (
                        f" · {asset.page + 1}" if len(assets) > 1 else ""
                    )
                records.extend(assets)
            return records
    original = str(path)
    group = path.parent.name
    if suffix in OFFICE:
        path = office_pdf(path, cache)
        suffix = ".pdf"
    if suffix in {".html", ".htm", ".md", ".markdown"}:
        output = cache / f"{uid()}.pdf"
        with PDF_LOCK:
            document_html(path, output, check)
        path, suffix = output, ".pdf"
    if suffix == ".txt":
        path, suffix = text_pdf(path, cache), ".pdf"
    if suffix == ".epub":
        output = cache / f"{uid()}.pdf"
        with PDF_LOCK, pdf.open(path) as book:
            book.layout(rect=pdf.paper_rect("a4"), fontsize=11)
            check()
            output.write_bytes(book.convert_to_pdf())
        path, suffix = output, ".pdf"
    if suffix in RAW:
        try:
            import rawpy
        except ImportError as error:
            raise ValueError("Install the raw extra / 请安装 raw 可选依赖") from error
        with rawpy.imread(str(path)) as camera:
            frame = camera.postprocess(use_camera_wb=True)
        path, suffix = cache / f"{uid()}.png", ".png"
        Image.fromarray(frame).save(path, dpi=(300, 300))
    if suffix in {".pdf", ".svg"}:
        with (
            PDF_LOCK,
            (
                pdf.open("svg", svg_bytes(path)) if suffix == ".svg" else pdf.open(path)
            ) as doc,
        ):
            if doc.needs_pass:
                authorization = doc.authenticate(password) if password else 0
                if not authorization:
                    raise PasswordRequired(
                        f"{label}: PDF password required / 需要正确的 PDF 密码"
                    )
                if not doc.permissions & pdf.PDF_PERM_PRINT and not authorization & 4:
                    raise ValueError(
                        f"{label}: PDF printing is restricted / PDF 禁止打印"
                    )
                path = cache / f"{uid()}.pdf"
                doc.save(path, encryption=pdf.PDF_ENCRYPT_NONE)
            records = []
            for index, page in enumerate(doc):
                check()
                records.append(
                    Asset(
                        str(path),
                        "svg" if suffix == ".svg" else "pdf",
                        convert(page.rect.width, "pt", "mm"),
                        convert(page.rect.height, "pt", "mm"),
                        index,
                        label if len(doc) == 1 else f"{label} · {index + 1}",
                        group=group,
                        original=original if str(path) != original else "",
                    )
                )
            return records
    if suffix not in IMAGES:
        raise ValueError(f"Unsupported format / 不支持的格式: {suffix}")
    records = []
    with Image.open(path) as image:
        frames = (
            getattr(image, "n_frames", 1)
            if suffix
            in {
                ".gif",
                ".tif",
                ".tiff",
                ".webp",
                ".png",
                ".apng",
                ".avif",
                ".heic",
                ".heif",
            }
            else 1
        )
        for index in range(
            1 if image.info.get("default_image") and frames > 1 else 0, frames
        ):
            check()
            image.seek(index)
            width, height = image.size
            dx, dy = image.info.get("dpi") or (300, 300)
            if not isinstance(dx, (int, float)):
                dx, dy = float(dx), float(dy)
            dx, dy = dx or 300, dy or 300
            exif = image.getexif()
            if exif.get(274, 1) in {5, 6, 7, 8}:
                width, height, dx, dy = height, width, dy, dx
            taken = exif.get_ifd(34665).get(36867, exif.get(306, ""))
            records.append(
                Asset(
                    str(path),
                    "image",
                    convert(width, "px", "mm", dx),
                    convert(height, "px", "mm", dy),
                    index,
                    label if frames == 1 else f"{label} · {index + 1}",
                    pixels=(width, height),
                    captured=str(taken),
                    color=image.mode,
                    group=group,
                    original=original if str(path) != original else "",
                )
            )
    return records


def collect(paths):
    found = []
    for selected in map(Path, paths):
        if selected.is_dir():
            found.extend(
                sorted(
                    (
                        path
                        for path in selected.rglob("*")
                        if path.is_file() and path.suffix.lower() in SUPPORTED
                    ),
                    key=natural,
                )
            )
        else:
            found.append(selected)
    return list(dict.fromkeys(found))
