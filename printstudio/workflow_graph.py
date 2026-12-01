"""A typed local DAG. Old sequence workflows remain available through batch.workflow."""

from __future__ import annotations

import copy
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path

from .model import Page, Project

# Each node defines its output sockets and the type required at each input.
NODES = {
    "import": ({}, {"assets": "assets"}),
    "project": ({}, {"document": "document"}),
    "branch": ({"assets": "assets"}, {"match": "assets", "other": "assets"}),
    "organize": ({"assets": "assets"}, {"assets": "assets"}),
    "generate": ({}, {"document": "document"}),
    "manifest": ({"file": "file"}, {"file": "file"}),
    "effects": ({"assets": "assets"}, {"assets": "assets"}),
    "group": ({"assets": "assets"}, {"groups": "groups"}),
    "layout": ({"assets": "assets"}, {"document": "document"}),
    "layout_each": ({"groups": "groups"}, {"document": "document"}),
    "join": ({"first": "assets", "second": "assets"}, {"assets": "assets"}),
    "append": ({"first": "document", "second": "document"}, {"document": "document"}),
    "variables": ({"document": "document"}, {"document": "document"}),
    "export": ({"document": "document"}, {"file": "file"}),
}


@dataclass
class Collection:
    assets: list
    effects: dict = field(default_factory=dict)


def graph(config):
    if (
        config.get("version") != 1
        or not isinstance(config.get("nodes"), list)
        or not 1 <= len(config["nodes"]) <= 250
    ):
        raise ValueError(
            "Use a version 1 graph with 1–250 nodes / 工作流图须为版本 1 且包含 1–250 个节点"
        )
    nodes = {}
    for row in config["nodes"]:
        if not isinstance(row, dict):
            raise TypeError("Node must be an object / 节点必须为 JSON 对象")
        key, kind = row.get("id"), row.get("type")
        if (
            not isinstance(key, str)
            or not key
            or "." in key
            or key in nodes
            or kind not in NODES
        ):
            raise ValueError(f"Invalid or duplicate node / 节点无效或重名: {key}")
        if not isinstance(row.get("params", {}), dict) or not isinstance(
            row.get("inputs", {}), dict
        ):
            raise ValueError(f"Invalid node settings / 节点设置无效: {key}")  # noqa: TRY004
        nodes[key] = row
    for key, row in nodes.items():
        inputs, _ = NODES[row["type"]]
        wired = row.get("inputs", {})
        if set(inputs) != set(wired):
            raise ValueError(f"Wrong input sockets / 输入端口不匹配: {key}")
        for slot, expected in inputs.items():
            link = wired[slot]
            if not isinstance(link, str):
                raise ValueError(f"Invalid link / 连线无效: {key}.{slot}")  # noqa: TRY004
            upstream, _, port = link.partition(".")
            if (
                upstream not in nodes
                or NODES[nodes[upstream]["type"]][1].get(port) != expected
            ):
                raise ValueError(
                    f"Port type mismatch / 端口类型不一致: {key}.{slot} ← {link}"
                )
    completed = set()
    order = []
    while len(order) < len(nodes):
        ready = [
            key
            for key, row in nodes.items()
            if key not in completed
            and all(
                link.split(".")[0] in completed
                for link in row.get("inputs", {}).values()
            )
        ]
        if not ready:
            raise ValueError("Workflow graph contains a cycle / 工作流图存在循环连线")
        order.extend(ready)
        completed.update(ready)
    return nodes, order


def portable_graph(configuration, target):
    """Leave relative input and output paths portable next to an exported graph."""
    from .storage import relative

    result = copy.deepcopy(configuration)
    base = Path(result.pop("base", Path.cwd())).resolve()
    parent = Path(target).resolve().parent

    def move(path):
        return relative((base / path).resolve(), parent) if path else path

    for node in result["nodes"]:
        params = node.get("params", {})
        if "paths" in params:
            params["paths"] = [move(path) for path in params["paths"]]
        for key in ("path", "records"):
            if key in params:
                params[key] = move(params[key])
    return result


def read_position(row):
    import math

    value = row.get("position", [])
    if (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(x, (float, int)) and math.isfinite(x) for x in value)
    ):
        return value
    return None


def _layer(review, collection, params):
    from .layout import sequence
    from .tools import TOOLS

    key = params.get("tool", "nup")
    if key not in TOOLS:
        raise ValueError(f"Unknown layout tool / 排版工具不存在: {key}")
    spec = TOOLS[key]
    sources = collection.assets
    chosen = (
        [
            sources[index] if index is not None else None
            for index in sequence(params.get("range", "all"), len(sources))
        ]
        if spec.requires_sources
        else []
    )
    defaults = {entry.key: entry.default for entry in spec.params}
    defaults.update(params.get("options", {}))
    sheet = Page(**params.get("paper", {}))
    pages = spec.generate(chosen, sheet, defaults, review, 0)
    if not pages:
        raise ValueError("Layout generated no sheets / 排版没有生成页面")
    for page in pages:
        for item in page.elements:
            if item.kind == "asset":
                item.effects = {
                    **collection.effects.get(item.asset, {}),
                    **item.effects,
                }
    return Project(pages, sources)


def _join(first, second):
    return Collection(
        list({item.id: item for item in [*first.assets, *second.assets]}.values()),
        {**first.effects, **second.effects},
    )


def _combine(first, second):
    if first.masters.keys() & second.masters.keys():
        same = all(
            first.masters[name] == second.masters[name]
            for name in first.masters.keys() & second.masters.keys()
        )
        if not same:
            raise ValueError(
                "Projects use different masters with the same name / 同名母版内容不同"
            )
    return replace(
        first,
        pages=[*first.pages, *second.pages],
        assets=list(
            {asset.id: asset for asset in [*first.assets, *second.assets]}.values()
        ),
        masters={**first.masters, **second.masters},
    )


def _execute(kind, params, ports, base, cache, check):
    from .batch import merge
    from .exports import archive_project, export_svg
    from .render import export_images, export_pdf
    from .sources import collect, inspect
    from .storage import load

    if kind == "import":
        paths = params.get("paths", [])
        if not isinstance(paths, list) or not paths:
            raise ValueError("Select input files / 请选择输入文件")
        imported = []
        for path in collect([base / entry for entry in paths]):
            check()
            imported.extend(inspect(path, cache, check=check))
        if not imported:
            raise ValueError("No supported files to import / 没有可导入文件")
        return {"assets": Collection(imported)}
    if kind == "project":
        return {"document": load(base / params["path"], cache, check)}
    if kind == "branch":
        collection = ports["assets"]
        yes, no = [], []
        for item in collection.assets:
            check()
            accepted = params.get("types", [])
            source_type = Path(item.original or item.path).suffix.lower().lstrip(".")
            longest_side = max(item.pixels or (0, 0))
            collection_target = (
                yes
                if (
                    (not accepted or source_type in accepted or item.kind in accepted)
                    and longest_side >= params.get("min_pixels", 0)
                )
                else no
            )
            collection_target.append(item)
        return {
            "match": Collection(yes, collection.effects),
            "other": Collection(no, collection.effects),
        }
    if kind == "organize":
        from .sources import natural
        from .storage import sha256_file

        collection = ports["assets"]
        assets = list(collection.assets)
        order = params.get("order", "name")
        if order not in {"name", "date", "size", "input"}:
            raise ValueError("Unknown asset sort key / 素材排序参数无效")
        hashed, seen, ordered = {}, set(), []
        for item in assets:
            check()
            path = item.original or item.path
            if params.get("dedupe", False):
                if path not in hashed:
                    hashed[path] = sha256_file(path, check)
                key = (hashed[path], item.page, item.rotation)
                if key in seen:
                    continue
                seen.add(key)
            attr = {
                "name": natural(item.label),
                "date": item.captured or "",
                "size": (item.width * item.height),
                "input": 0,
            }[order]
            ordered.append((attr, item))
        if order != "input":
            ordered.sort(key=lambda pair: pair[0], reverse=bool(params.get("reverse")))
        return {"assets": Collection([item for _, item in ordered], collection.effects)}
    if kind == "effects":
        source = ports["assets"]
        changes = params.get("values", {})
        return {
            "assets": Collection(
                source.assets,
                {
                    item.id: {**source.effects.get(item.id, {}), **changes}
                    for item in source.assets
                },
            )
        }
    if kind == "join":
        return {"assets": _join(ports["first"], ports["second"])}
    if kind == "append":
        return {"document": _combine(ports["first"], ports["second"])}
    if kind == "group":
        source = ports["assets"]
        mode = params.get("by", "folder")
        groups = defaultdict(list)
        for asset in source.assets:
            check()
            if mode == "type":
                name = asset.kind
            elif mode == "date":
                name = asset.captured[:7].replace(":", "-") or "Unknown date"
            elif mode == "folder":
                name = asset.group or Path(asset.original or asset.path).parent.name
            else:
                raise ValueError("Unknown grouping method / 无效的分组方式")
            groups[name].append(asset)
        if not 1 <= len(groups) <= 250:
            raise ValueError("Grouping supports 1–250 batches / 分组需要 1–250 个批次")
        return {
            "groups": [
                (name, Collection(items, source.effects))
                for name, items in groups.items()
            ]
        }
    if kind == "generate":
        return {"document": _layer(Project(), Collection([]), params)}
    if kind == "layout":
        return {"document": _layer(Project(), ports["assets"], params)}
    if kind == "layout_each":
        project = None
        for name, batch in ports["groups"]:
            check()
            applied = _layer(Project(), batch, params)
            applied.pages = [
                replace(page, name=f"{name} · {page.name}".strip())
                for page in applied.pages
            ]
            project = _combine(project, applied) if project else applied
        return {"document": project}
    if kind == "variables":
        document = ports["document"]
        index = int(params.get("page", 1)) - 1
        if not 0 <= index < len(document.pages):
            raise ValueError("Template page is out of range / 变量模板页超出范围")
        merged = merge(
            document,
            document.pages[index],
            base / params["records"],
            cache,
            check=check,
            empty=params.get("empty", "error"),
            name_field=params.get("name_field", ""),
        )
        return {"document": merged}
    if kind == "manifest":
        import json

        from .storage import atomic_target, sha256_file

        destination = base / params["path"]
        files = []
        for path in map(Path, ports["file"]):
            check()
            files.append(
                {
                    "file": str(path),
                    "bytes": path.stat().st_size,
                    "sha256": sha256_file(path, check),
                }
            )
        with atomic_target(destination) as staged:
            staged.write_text(
                json.dumps(files, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            check()
        return {"file": [str(destination)]}
    if kind == "export":
        document = ports["document"]
        destination = base / params["path"]
        if destination.resolve() in {
            Path(path).resolve()
            for asset in document.assets
            for path in (asset.path, asset.original)
            if path
        }:
            raise ValueError("Export cannot replace source files / 输出不能覆盖源文件")
        dpi = int(params.get("dpi", 300))
        if not 36 <= dpi <= 2400:
            raise ValueError("DPI must be 36–2400 / DPI 范围为 36–2400")
        suffix = destination.suffix.lower()
        if suffix == ".pdf":
            export_pdf(
                document,
                destination,
                dpi=dpi,
                check=check,
                output_intent=document.settings.get("icc")
                if document.settings.get("icc_pdf")
                else None,
            )
        elif suffix == ".zip":
            archive_project(
                document,
                destination,
                dpi=dpi,
                formats=params.get("formats", ["pdf", "png"]),
                grouping=params.get("group", "page"),
                pattern=params.get("name", "{page:03d}-{name}"),
                check=check,
            )
        elif suffix == ".svg":
            if len(document.pages) != 1:
                raise ValueError(
                    "SVG node outputs one page; use ZIP for multiple / SVG 节点只输出单页，多页使用 ZIP"
                )
            export_svg(document, destination, dpi=dpi, check=check)
        elif suffix in {".png", ".tiff", ".jpg", ".webp"}:
            return {
                "file": [
                    str(path)
                    for path in export_images(
                        document, destination, dpi=dpi, check=check
                    )
                ]
            }
        else:
            raise ValueError(
                f"Unsupported output extension / 不支持的输出格式: {suffix}"
            )
        return {"file": [str(destination)]}
    raise ValueError(f"Unknown node / 节点不存在: {kind}")


def run_graph(
    config,
    cache,
    *,
    base=None,
    target=None,
    check=lambda: None,
    progress=lambda _: None,
):
    nodes, order = graph(config)
    if base is None:
        base = config.get("base", Path.cwd())
    base = Path(base)
    if target:
        if target not in nodes:
            raise ValueError(f"Unknown target node / 目标节点不存在: {target}")
        need = {target}
        for key in reversed(order):
            if key in need:
                need.update(
                    link.split(".")[0] for link in nodes[key].get("inputs", {}).values()
                )
        order = [key for key in order if key in need]
    consumers = defaultdict(int)
    for key in order:
        for link in nodes[key].get("inputs", {}).values():
            consumers[link] += 1
    cache_data = {}
    report = []
    for step, key in enumerate(order, 1):
        check()
        row = nodes[key]
        ports = {}
        for input_name, link in row.get("inputs", {}).items():
            ports[input_name] = cache_data[link]
            consumers[link] -= 1
            if consumers[link] == 0:
                del cache_data[link]
        try:
            outputs = _execute(
                row["type"], row.get("params", {}), ports, base, cache, check
            )
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
            raise ValueError(f"{key} ({row['type']}): {error}") from error
        summary = {}
        for port, value in outputs.items():
            key_port = f"{key}.{port}"
            if target == key or consumers[key_port]:
                cache_data[key_port] = value
            summary[port] = (
                len(value.pages)
                if isinstance(value, Project)
                else len(value.assets)
                if isinstance(value, Collection)
                else value
                if port == "file"
                else len(value)
            )
        report.append({"node": key, "type": row["type"], "outputs": summary})
        progress(step * 100 // len(order))
    return report, cache_data
