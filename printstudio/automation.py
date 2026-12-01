"""Persistent local workflow jobs and opt-in folder polling."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from pathlib import Path

from .model import uid
from .sources import SUPPORTED, natural
from .storage import atomic_target

ACTIONS = {"import", "filter", "effects", "grid", "layout", "export_pdf", "export"}


def validate(configuration):
    if isinstance(configuration, dict) and "nodes" in configuration:
        from .workflow_graph import graph

        graph(configuration)
        return configuration
    if (
        not isinstance(configuration, dict)
        or not isinstance(configuration.get("steps"), list)
        or not configuration["steps"]
    ):
        raise ValueError("A workflow needs at least one step / 工作流至少需要一个步骤")
    sources = layout = False
    for number, step in enumerate(configuration["steps"], 1):
        if not isinstance(step, dict) or step.get("action") not in ACTIONS:
            raise ValueError(f"Invalid workflow step / 无效步骤 {number}")
        action = step["action"]
        if action == "import":
            if layout or not isinstance(step.get("paths"), list) or not step["paths"]:
                raise ValueError(
                    f"Select input files on step / 请设置步骤的输入文件 {number}"
                )
            sources = True
        elif action == "filter" and (not sources or layout):
            raise ValueError(
                f"Filter must follow import and precede layout / 筛选须介于导入与排版之间 {number}"
            )
        elif action in {"grid", "layout"}:
            if not sources and (
                action == "grid"
                or step.get("tool")
                not in {
                    "paper",
                    "labels",
                    "calendar",
                    "certificate",
                    "net",
                    "quality",
                    "learning",
                    "vision",
                }
            ):
                raise ValueError(
                    f"Layout needs an input step / 排版步骤缺少输入 {number}"
                )
            layout = True
        elif action in {"export_pdf", "export"} and (
            not layout or not step.get("path")
        ):
            raise ValueError(
                f"Export needs a layout and path / 输出需要排版和路径 {number}"
            )
    return configuration


def read_workflow(path):
    path = Path(path).resolve()
    if path.stat().st_size > 8 * 1024**2:
        raise ValueError("Workflow exceeds 8 MiB / 工作流超过 8 MiB")
    workflow = validate(json.loads(path.read_text(encoding="utf-8")))
    if "nodes" in workflow:
        workflow["base"] = str(path.parent)
        return workflow
    for step in workflow["steps"]:
        if step["action"] == "import":
            step["paths"] = [str(path.parent / source) for source in step["paths"]]
        if step["action"] in {"export_pdf", "export"}:
            step["path"] = str(path.parent / step["path"])
    return workflow


class Queue:
    """Written on the UI thread; a job is persisted as running before dispatch."""

    def __init__(self, path):
        self.path = Path(path)
        self.jobs = (
            json.loads(self.path.read_text(encoding="utf-8"))
            if self.path.exists()
            else []
        )
        interrupted = [job for job in self.jobs if job["status"] == "running"]
        for job in interrupted:
            job.update(status="interrupted", detail="Application exited while running")
        if interrupted:
            self.write()

    def write(self):
        with atomic_target(self.path, overwrite=True) as target:
            target.write_text(
                json.dumps(self.jobs, indent=2, ensure_ascii=False), encoding="utf-8"
            )

    def add(self, title, configuration, priority=0):
        config = copy.deepcopy(validate(configuration))
        job = {
            "id": uid(),
            "title": title,
            "configuration": config,
            "priority": priority,
            "status": "pending",
            "detail": "",
            "created": datetime.now(UTC).isoformat(),
        }
        self.jobs.append(job)
        self.write()
        return job

    def get(self, key):
        return next(job for job in self.jobs if job["id"] == key)

    def next(self, key=None):
        pending = [
            job
            for job in self.jobs
            if job["status"] == "pending" and (key is None or job["id"] == key)
        ]
        if not pending:
            return None
        job = max(pending, key=lambda job: job["priority"])
        job.update(status="running", detail="")
        self.write()
        return job

    def finish(self, key, status, detail=""):
        self.get(key).update(status=status, detail=detail)
        self.write()

    def retry(self, key):
        if self.get(key)["status"] in {"failed", "cancelled", "interrupted"}:
            self.finish(key, "pending")

    def prioritize(self, key):
        job = self.get(key)
        if job["status"] == "pending":
            job["priority"] = max(other["priority"] for other in self.jobs) + 1
            self.write()


class FolderWatch:
    """A file becomes eligible after two identical stat samples."""

    def __init__(self, source, destination, processed=None):
        self.source, self.destination = (
            Path(source).resolve(),
            Path(destination).resolve(),
        )
        if not self.source.is_dir() or self.destination.is_relative_to(self.source):
            raise ValueError(
                "Choose a source folder and a separate output folder / 输出目录须位于来源目录外"
            )
        self.previous = {}
        self.processed = processed or {}

    def poll(self):
        current = {}
        ready = []
        for path in sorted(self.source.iterdir(), key=natural):
            if (
                not path.is_file()
                or path.is_symlink()
                or path.suffix.lower() not in SUPPORTED
                or path.name.startswith(".")
            ):
                continue
            try:
                stat = path.stat()
            except FileNotFoundError:
                continue
            stamp = [stat.st_size, stat.st_mtime_ns]
            current[path] = stamp
            if (
                stamp[0]
                and self.previous.get(path) == stamp
                and self.processed.get(str(path)) != stamp
            ):
                ready.append((path, stamp))
        self.previous = current
        return ready

    def acknowledge(self, path, stamp):
        self.processed[str(path)] = stamp
