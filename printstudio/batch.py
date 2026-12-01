from __future__ import annotations

import csv
import html
import json
import re
from dataclasses import replace
from pathlib import Path

from openpyxl import load_workbook

from .layout import grid, sequence
from .model import Project, uid
from .sources import collect, inspect


def records(path):
    path = Path(path)
    kind = path.suffix.lower()
    if kind == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
    elif kind == ".xlsx":
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            rows_iter = workbook.active.values
            names = [str(name) for name in next(rows_iter, [])]
            rows = [dict(zip(names, row)) for row in rows_iter]
        finally:
            workbook.close()
    elif kind == ".json":
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
    else:
        raise ValueError("Choose CSV, XLSX, or JSON / 请选择 CSV、XLSX 或 JSON")
    if (
        not isinstance(rows, list)
        or not rows
        or not all(isinstance(row, dict) for row in rows)
    ):
        raise ValueError("Data must contain records / 数据应包含记录列表")
    return rows


def merge(
    project,
    template,
    path,
    cache,
    prefix="",
    suffix="",
    digits=3,
    check=lambda: None,
    *,
    rows=None,
    empty="error",
    name_field="",
):
    pattern = re.compile(r"\{([^{}]+)\}")
    assets = list(project.assets)
    pages = []
    files = {}
    for index, row in enumerate(records(path) if rows is None else rows, 1):
        check()
        row = {"n": prefix + str(index).zfill(digits) + suffix, **row}

        def substitute(match, escape=False, row=row, index=index):
            key = match[1]
            if key in {"page", "pages"} and key not in row:
                return match[0]
            if key not in row or row[key] is None:
                if empty == "blank":
                    return ""
                raise ValueError(f"Record {index} / 第 {index} 条：缺少字段 {key}")
            return html.escape(str(row[key])) if escape else str(row[key])

        copies = int(row.get("_copies", 1))
        if not 1 <= copies <= 1000:
            raise ValueError(f"Record {index}: invalid _copies / 份数无效")
        elements = []
        for element in template.elements:
            value = pattern.sub(
                lambda match, substitute=substitute, escape=element.kind == "rich": (
                    substitute(match, escape)
                ),
                element.text,
            )
            source = element.asset
            if element.kind == "asset" and element.text:
                file = Path(path).parent / value
                if file not in files:
                    files[file] = inspect(file, cache, check=check)[0]
                    assets.append(files[file])
                source = files[file].id
            table = [
                [replace_cell(cell, pattern, substitute) for cell in line]
                for line in element.table
            ]
            elements.append(
                replace(element, text=value, asset=source, table=table, id=uid())
            )
        pages.extend(
            replace(
                template,
                name=(str(row.get(name_field) or index) if name_field else str(index)),
                elements=[replace(e, id=uid()) for e in elements],
            )
            for _ in range(copies)
        )
    return Project(
        pages, assets, project.title, dict(project.settings), project.masters
    )


def replace_cell(cell, pattern, substitute):
    if isinstance(cell, dict):
        return {**cell, "text": pattern.sub(substitute, str(cell.get("text", "")))}
    return pattern.sub(substitute, cell) if isinstance(cell, str) else cell


def workflow(configuration, cache, check=lambda: None, progress=lambda value: None):
    from .automation import validate
    from .exports import archive_project
    from .model import Page
    from .render import export_images, export_pdf
    from .tools import TOOLS

    if "nodes" in configuration:
        from .workflow_graph import run_graph

        return run_graph(configuration, cache, check=check, progress=progress)[0]

    assets = []
    effects = {}
    project = None
    for step in validate(configuration)["steps"]:
        check()
        action = step["action"]
        if action == "import":
            if project is not None:
                raise ValueError("Import must precede layout / 导入须在排版之前")
            for path in collect(step["paths"]):
                assets.extend(inspect(path, cache, check=check))
            if not assets:
                raise ValueError("No imported files / 未导入任何素材")
        elif action == "filter":
            accepted = set(step.get("types", []))
            lower = step.get("min_pixels", 0)
            upper = step.get("max_mib")
            assets = [
                asset
                for asset in assets
                if (
                    not accepted
                    or asset.kind in accepted
                    or Path(asset.original or asset.path).suffix.lstrip(".").lower()
                    in accepted
                )
                and (not lower or max(asset.pixels or (0, 0)) >= lower)
                and (not upper or Path(asset.path).stat().st_size <= upper * 1024**2)
            ]
        elif action == "effects":
            effects.update(step["values"])
            if project:
                for page in project.pages:
                    for element in page.elements:
                        if element.kind == "asset":
                            element.effects.update(step["values"])
        elif action in {"grid", "layout"}:
            tool = TOOLS.get(step.get("tool")) if action == "layout" else None
            if action == "layout" and tool is None:
                raise ValueError(
                    f"Invalid layout tool / 未知排版工具: {step.get('tool')}"
                )
            chosen = (
                [
                    assets[index] if index is not None else None
                    for index in sequence(step.get("range", "all"), len(assets))
                ]
                if tool is None or tool.requires_sources
                else []
            )
            sheet = Page(**step.get("paper", {}))
            values = step.get("options", {})
            if tool:
                defaults = {param.key: param.default for param in tool.params}
                defaults.update(values)
                pages = tool.generate(chosen, sheet, defaults, project or Project(), 0)
            else:
                pages = grid(chosen, sheet, **values)
            if not pages:
                raise ValueError("Workflow layout produced no pages / 工作流未生成页面")
            for page in pages:
                for element in page.elements:
                    if element.kind == "asset":
                        element.effects = effects.copy()
            project = Project(pages, assets)
        elif action in {"export_pdf", "export"}:
            if project is None:
                raise ValueError("Export requires a layout / 导出前需要排版")
            path = Path(step["path"])
            dpi = step.get("dpi", 300)
            if action == "export_pdf" or path.suffix.lower() == ".pdf":
                export_pdf(project, path, dpi=dpi, check=check, progress=progress)
            elif path.suffix.lower() == ".zip":
                archive_project(
                    project,
                    path,
                    dpi=dpi,
                    formats=step.get("formats", ["pdf", "png"]),
                    pattern=step.get("name", "{page:03d}-{name}"),
                    grouping=step.get("grouping", "page"),
                    check=check,
                    progress=progress,
                )
            else:
                export_images(project, path, dpi=dpi, check=check, progress=progress)
        else:
            raise ValueError(f"Unknown workflow action / 未知工作流步骤: {action}")
    return project
