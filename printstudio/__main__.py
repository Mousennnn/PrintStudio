from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import __version__


def parser():
    cli = argparse.ArgumentParser(
        prog="Print Studio", description="Offline desktop printing workstation"
    )
    cli.add_argument("--version", action="version", version=__version__)
    commands = cli.add_subparsers(dest="command")
    desktop = commands.add_parser("gui", help="Open the desktop application")
    desktop.add_argument("project", nargs="?")
    export = commands.add_parser("export", help="Render a saved project")
    export.add_argument("project")
    export.add_argument("output")
    export.add_argument("--pages", default="all")
    export.add_argument("--tiff-compression", choices=["raw", "tiff_deflate"])
    export.add_argument(
        "--dpi", type=int, default=300, choices=range(36, 2401), metavar="36–2400"
    )
    workflow = commands.add_parser("workflow", help="Run a local JSON workflow")
    workflow.add_argument("configuration")
    workflow.add_argument("--json", action="store_true")
    workflow.add_argument("--target", help="Run ancestors and this node in a graph")
    preflight = commands.add_parser("check", help="Check a project and report findings")
    preflight.add_argument("project")
    preflight.add_argument("--json", action="store_true")
    layouts = commands.add_parser(
        "layout", help="Run a registered layout tool and export"
    )
    layouts.add_argument("tool")
    layouts.add_argument("output")
    layouts.add_argument("inputs", nargs="*")
    layouts.add_argument(
        "--paper", default="{}", help='Paper JSON such as {"width":297,"height":210}'
    )
    layouts.add_argument(
        "--options", default="{}", help="Tool parameters as a JSON object"
    )
    layouts.add_argument("--pages", default="all")
    layouts.add_argument("--dpi", type=int, default=300)
    layouts.add_argument("--json", action="store_true")
    commands.add_parser(
        "tools", help="List registered layout tools and parameter definitions"
    )
    env = commands.add_parser("environment", help="Check or repair dependencies without launching Qt")
    env.add_argument("--repair", choices=("safe", "advanced"), help="Preview and confirm a repair plan")
    return cli


def launch(path=None, *, on_started=None):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QApplication

    from .gui import Window

    app = QApplication(sys.argv[:1])
    app.setOrganizationName("Print Studio")
    app.setApplicationName("Print Studio")
    app.setApplicationVersion(__version__)
    app.setStyle("Fusion")
    font = QFont(app.font())
    font.setFamilies(
        [
            "Segoe UI",
            "PingFang SC",
            "Microsoft YaHei UI",
            "Noto Sans CJK SC",
            "Noto Sans",
        ]
    )
    app.setFont(font)
    window = Window()
    window.show()
    if on_started is not None:
        QTimer.singleShot(0, on_started)
    QTimer.singleShot(0, window.canvas.fit_paper)
    QTimer.singleShot(0, lambda: window.initial_workspace(path))
    return app.exec()


def repair_environment(advanced):
    from datetime import UTC, datetime

    from .environment import execute_plan, resolve_plan

    try:
        plan = resolve_plan(advanced)
        if not plan.changes:
            print("No dependency changes required / 无需变更依赖")
            return 0
        print(f"{plan.interpreter} · pip\n{plan.target}")
        for change in plan.changes:
            print(f"{change.name} {change.before or '(missing)'} -> {change.after} · {change.feature[1]}")
        if not sys.stdin.isatty() or input("Apply this plan? [y/N] ").strip().lower() != "y":
            return 1
        if any(change.before for change in plan.changes) and input(
            "Replace installed versions? [y/N] "
        ).strip().lower() != "y":
            return 1
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
        log = Path(sys.prefix) / "printstudio-repair-logs" / f"install-{stamp}.log"
        print(f"Log / 日志: {log}")
        execute_plan(plan, log, print, confirmed=True)
    except (OSError, ValueError, RuntimeError, EOFError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


def main(argv=None, *, on_started=None):
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) == 3 and arguments[0] == "_office-probe":
        from .environment_diagnostics import office_probe

        return office_probe(Path(arguments[1]), Path(arguments[2]))
    options = parser().parse_args(arguments)
    if options.command == "environment":
        if options.repair:
            return repair_environment(options.repair == "advanced")
        from .environment import dependencies, report

        rows = dependencies()
        print(json.dumps(report(rows, []), ensure_ascii=True, indent=2))
        return 1 if any(row.required and row.status not in {"compatible", "bundled"} for row in rows) else 0
    if options.command in {None, "gui"}:
        return launch(getattr(options, "project", None), on_started=on_started)
    if options.command == "tools":
        from dataclasses import asdict

        from .tools import TOOLS

        print(
            json.dumps(
                {
                    key: {
                        "name": item.en,
                        "name_zh": item.zh,
                        "requires_sources": item.requires_sources,
                        "parameters": [asdict(value) for value in item.params],
                    }
                    for key, item in TOOLS.items()
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    from .automation import read_workflow
    from .batch import workflow
    from .exports import archive_project, export_svg
    from .layout import sequence
    from .printing import Calibration
    from .render import export_images, export_pdf
    from .storage import load

    try:
        with tempfile.TemporaryDirectory(prefix="printstudio-cli-") as cache:
            if options.command == "workflow":
                configuration = read_workflow(options.configuration)
                if "nodes" in configuration:
                    from .workflow_graph import run_graph

                    report, _ = run_graph(configuration, cache, target=options.target)
                else:
                    if options.target:
                        raise ValueError("--target is only valid for a graph")
                    result = workflow(configuration, cache)
                    report = {"pages": len(result.pages) if result is not None else 0}
                if options.json:
                    print(json.dumps(report, ensure_ascii=False))
            elif options.command == "layout":
                from .tools import TOOLS

                if options.tool not in TOOLS:
                    raise ValueError("Unknown registered tool: " + options.tool)
                if not 36 <= options.dpi <= 2400:
                    raise ValueError("DPI must be 36–2400")
                actions = []
                if options.inputs:
                    actions.append({"action": "import", "paths": options.inputs})
                actions.append(
                    {
                        "action": "layout",
                        "tool": options.tool,
                        "paper": json.loads(options.paper),
                        "options": json.loads(options.options),
                        "range": options.pages,
                    }
                )
                actions.append(
                    {"action": "export", "path": options.output, "dpi": options.dpi}
                )
                result = workflow({"steps": actions}, cache)
                if options.json:
                    print(
                        json.dumps(
                            {"pages": len(result.pages), "output": options.output},
                            ensure_ascii=False,
                        )
                    )
            elif options.command == "check":
                from dataclasses import asdict

                from .preflight import inspect_report

                items = inspect_report(load(options.project, cache))
                if options.json:
                    print(
                        json.dumps([asdict(item) for item in items], ensure_ascii=False)
                    )
                else:
                    for item in items:
                        print(f"{item.level} {item.page}: {item.en}")
                return 2 if any(item.level == "error" for item in items) else 0
            else:
                project = load(options.project, cache)
                selected = sequence(options.pages, len(project.pages))
                if None in selected:
                    raise ValueError("Export ranges cannot contain blank")
                output = Path(options.output).resolve()
                if project.settings.get("calibration_enabled") and project.settings.get(
                    "calibration"
                ):
                    project = Calibration(**project.settings["calibration"]).apply(
                        project, project.settings.get("calibration_stock")
                    )
                if output.suffix.lower() == ".pdf":
                    export_pdf(
                        project,
                        output,
                        selected,
                        options.dpi,
                        output_intent=project.settings.get("icc")
                        if project.settings.get("icc_pdf")
                        else None,
                    )
                elif output.suffix.lower() == ".zip":
                    archive_project(project, output, indexes=selected, dpi=options.dpi)
                elif output.suffix.lower() == ".svg":
                    for number, index in enumerate(selected, 1):
                        target = (
                            output
                            if len(selected) == 1
                            else output.with_stem(f"{output.stem}-{number:03d}")
                        )
                        export_svg(project, target, index, options.dpi)
                elif output.suffix.lower() in {
                    ".png",
                    ".jpg",
                    ".jpeg",
                    ".tif",
                    ".tiff",
                    ".webp",
                    ".bmp",
                }:
                    export_images(
                        project,
                        output,
                        selected,
                        options.dpi,
                        tiff_compression=options.tiff_compression
                        or project.settings.get("tiff_compression", "tiff_deflate"),
                        icc=project.settings.get("icc"),
                        intent=project.settings.get("icc_intent", 1),
                        black_point=project.settings.get("icc_bpc", False),
                    )
                else:
                    raise ValueError("Unsupported output extension")
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
        print(f"Print Studio: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
