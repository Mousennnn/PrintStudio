"""Named, checksummed multi-format delivery using the regular composition pipeline."""

from __future__ import annotations

import hashlib
import json
import re
import string
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import pymupdf as pdf

from .render import Renderer, export_images, export_pdf, numbered
from .storage import atomic_target

INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def filename(pattern, fields):
    parts = list(string.Formatter().parse(pattern))
    for _, key, spec, conversion in parts:
        if key is not None and (
            key not in fields
            or conversion
            or not re.fullmatch(r"(?:0?[1-9]?\d?d)?", spec)
            or (spec and not isinstance(fields[key], int))
        ):
            raise ValueError(f"Invalid file name field / 文件名字段无效: {key}")
    name = (
        INVALID_CHARS.sub("_", pattern.format_map(fields))
        .strip(" .")[:120]
        .rstrip(" .")
    )
    if not name:
        raise ValueError("Output name is empty / 输出名称为空")
    if name.split(".", 1)[0].upper() in RESERVED:
        name = "_" + name
    return name


def export_svg(
    project,
    output,
    index=0,
    dpi=300,
    *,
    overwrite=False,
    check=lambda: None,
    guides=True,
):
    output = Path(output)
    with (
        atomic_target(output, overwrite) as staged,
        Renderer(project, dpi) as renderer,
        pdf.open() as doc,
    ):
        model = numbered(
            project.effective_page(project.pages[index]), index, len(project.pages)
        )
        page = renderer.draw_page(doc, model, check, print_guides=guides)
        svg = page.get_svg_image(text_as_path=True)
        # The document rectangle is in PostScript points. An explicit unit gives physical size in SVG viewers.
        svg = re.sub(
            r'(<svg\b[^>]*?\bwidth=")[^"]+(")',
            lambda m: f"{m[1]}{model.width:g}mm{m[2]}",
            svg,
            count=1,
        )
        svg = re.sub(
            r'(<svg\b[^>]*?\bheight=")[^"]+(")',
            lambda m: f"{m[1]}{model.height:g}mm{m[2]}",
            svg,
            count=1,
        )
        staged.write_text(svg, encoding="utf-8")
        check()


def checksums(paths):
    result = []
    for path in paths:
        with path.open("rb") as stream:
            result.append(
                {
                    "file": path.name,
                    "bytes": path.stat().st_size,
                    "sha256": hashlib.file_digest(stream, "sha256").hexdigest(),
                }
            )
    return result


def archive_project(
    project,
    destination,
    *,
    indexes=None,
    formats=("pdf", "png"),
    pattern="{page:03d}-{name}",
    grouping="page",
    dpi=300,
    guides=True,
    overwrite=False,
    check=lambda: None,
    progress=lambda _: None,
):
    pages = list(range(len(project.pages)) if indexes is None else indexes)
    if not pages:
        raise ValueError("No pages selected / 未选择页面")
    formats = list(dict.fromkeys(fmt.strip(". ").lower() for fmt in formats))
    if not formats or set(formats) - {"pdf", "png", "svg", "jpg", "tiff", "webp"}:
        raise ValueError("Unsupported archive format / ZIP 中指定了不支持的格式")
    if grouping not in {"page", "signature", "record", "all"}:
        raise ValueError("Unknown archive grouping / 无效的分组方式")

    groups = {}
    for number, index in enumerate(pages, 1):
        page = project.pages[index]
        key = {
            "page": number,
            "signature": page.signature,
            "record": page.name,
            "all": 0,
        }[grouping]
        groups.setdefault(key, []).append(index)
    seen = set()
    with (
        atomic_target(destination, overwrite) as staged,
        TemporaryDirectory(prefix="printstudio-output-") as temp,
    ):
        folder = Path(temp)
        files = []
        count = 0
        total = len(groups) * len(formats)
        for serial, group_indexes in enumerate(groups.values(), 1):
            page = project.pages[group_indexes[0]]
            name = filename(
                pattern,
                {
                    "title": project.title,
                    "name": page.name or f"Page {group_indexes[0] + 1}",
                    "page": group_indexes[0] + 1,
                    "group": serial,
                    "signature": page.signature,
                    "side": page.side or "single",
                },
            )
            candidate, suffix = name, 2
            while candidate.casefold() in seen:
                candidate = f"{name}-{suffix}"
                suffix += 1
            seen.add(candidate.casefold())
            for fmt in formats:
                check()
                output = folder / f"{candidate}.{fmt}"
                if fmt == "pdf":
                    export_pdf(
                        project,
                        output,
                        group_indexes,
                        dpi,
                        check=check,
                        guides=guides,
                        output_intent=project.settings.get("icc")
                        if project.settings.get("icc_pdf")
                        else None,
                    )
                    files.append(output)
                elif fmt == "svg":
                    for seq, index in enumerate(group_indexes, 1):
                        target = (
                            output
                            if len(group_indexes) == 1
                            else output.with_stem(f"{output.stem}-{seq:03d}")
                        )
                        export_svg(
                            project, target, index, dpi, check=check, guides=guides
                        )
                        files.append(target)
                else:
                    files.extend(
                        export_images(
                            project,
                            output,
                            group_indexes,
                            dpi,
                            check=check,
                            guides=guides,
                            tiff_compression=project.settings.get(
                                "tiff_compression", "tiff_deflate"
                            ),
                            icc=project.settings.get("icc")
                            if fmt in {"png", "jpg", "tiff"}
                            else None,
                            intent=project.settings.get("icc_intent", 1),
                            black_point=project.settings.get("icc_bpc", False),
                        )
                    )
                count += 1
                progress(count * 90 // total)
        with ZipFile(staged, "w", ZIP_DEFLATED) as archive:
            manifest = checksums(files)
            for path in files:
                check()
                archive.write(path, path.name)
            archive.writestr(
                "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False)
            )
        check()
    progress(100)
