"""Printable per-volume indexes and source-file checksums."""

from __future__ import annotations

from pathlib import Path

from .layout import fresh
from .model import Element, Project
from .storage import sha256_file


def inventory(
    folders, capacity, *, checksums=True, check=lambda: None, progress=lambda _: None
):
    roots = list(dict.fromkeys(Path(folder).resolve() for folder in folders))
    if not roots or not all(root.is_dir() for root in roots) or capacity < 1:
        raise ValueError(
            "Choose source folders and a positive capacity / 请选择目录和有效容量"
        )
    records = []
    for root_no, root in enumerate(roots, 1):
        for path in sorted(
            root.rglob("*"), key=lambda item: item.as_posix().casefold()
        ):
            check()
            if (
                path.is_symlink()
                or not path.is_file()
                or not path.resolve().is_relative_to(root)
            ):
                continue
            size = path.stat().st_size
            if size > capacity:
                raise ValueError(
                    f"File exceeds one volume / 文件超过单卷容量: {path.name}"
                )
            name = f"{root_no:02d}-{root.name}/{path.relative_to(root).as_posix()}"
            records.append({"source": str(path), "name": name, "size": size})
    if not records:
        raise ValueError("No files were found / 所选目录没有文件")
    groups = [{"size": 0, "files": []}]
    for i, entry in enumerate(records, 1):
        check()
        current = groups[-1]
        if current["size"] + entry["size"] > capacity:
            current = {"size": 0, "files": []}
            groups.append(current)
        if checksums:
            entry["sha256"] = sha256_file(entry["source"], check)
        current["files"].append(
            {key: value for key, value in entry.items() if key != "source"}
        )
        current["size"] += entry["size"]
        progress(i * 100 // len(records))
    return groups


def archive_pages(groups, sheet, prefix="Archive"):
    x, y, w, h = sheet.area
    if min(w, h) < 35:
        raise ValueError("Archive index area is too small / 归档索引版面太小")
    per_page = max(1, int((h - 24) / 8))
    result = []
    for index, group in enumerate(groups, 1):
        label = f"{prefix} {index:03d}"
        for offset in range(0, len(group["files"]), per_page):
            paper = fresh(sheet, label)
            paper.signature = index
            paper.elements.append(
                Element("text", x, y, w, 11, text=label, font="bold", font_size=21)
            )
            summary = f"{len(group['files'])} files · {group['size'] / 1024**2:.2f} MiB · {{page}} / {{pages}}"
            paper.elements.append(
                Element(
                    "text", x, y + 12, w, 7, text=summary, font_size=10, fill="#344e6b"
                )
            )
            for row, item in enumerate(group["files"][offset : offset + per_page]):
                top = y + 22 + row * 8
                paper.elements.append(
                    Element("text", x, top, w * 0.83, 7, text=item["name"], font_size=9)
                )
                paper.elements.append(
                    Element(
                        "text",
                        x + w * 0.83,
                        top,
                        w * 0.17,
                        7,
                        text=f"{item['size']:,}",
                        font_size=9,
                        align="right",
                    )
                )
                paper.guides.append((x, top + 7, x + w, top + 7))
            result.append(paper)
    return Project(result, title=prefix, settings={"archive_manifest": groups})
