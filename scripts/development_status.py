"""Generate the requirement ledger and atomically record verified checkpoints."""

from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from printstudio.storage import atomic_target

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DEV = DOCS / "development"
PLAN = DOCS / "PRINT_STUDIO_MASTER_PLAN.md"
VERSIONS = dict(
    zip("ABCDEFG", ("0.3.0", "0.4.0", "0.5.0", "0.6.0", "0.8.0", "0.9.0", "1.0.0"))
)


def write(path, text):
    with atomic_target(path, overwrite=True) as target:
        target.write_text(text, encoding="utf-8")


def timestamp():
    return datetime.now(UTC).isoformat(timespec="seconds")


def ledger():
    chapter = None
    for line_no, line in enumerate(PLAN.read_text(encoding="utf-8").splitlines(), 1):
        if found := re.match(r"## ([A-G]\d+)\. (.+)", line):
            chapter, title, number = found[1], found[2], 0
            continue
        if line.startswith(("# ", "## ", "**")):
            chapter = None
            continue
        if not chapter or not line.strip() or line == "---":
            continue
        if line.startswith("|"):
            if chapter == "F2":
                columns = [part.strip() for part in line.strip("|").split("|")]
                if (
                    len(columns) >= 2
                    and columns[0] != "场景"
                    and set(columns[0]) - {"-", ":"}
                ):
                    yield (
                        f"F2-S{line_no}",
                        title,
                        VERSIONS["F"],
                        f"PRINT_STUDIO_MASTER_PLAN.md:{line_no}",
                        " · ".join(columns),
                    )
            continue
        for clause in re.split(r"[。；](?=[^”])", line.removeprefix("- ").strip()):
            if clause := clause.strip().rstrip("。；"):
                number += 1
                yield (
                    f"{chapter}-{number:02}",
                    title,
                    VERSIONS[chapter[0]],
                    f"PRINT_STUDIO_MASTER_PLAN.md:{line_no}",
                    clause,
                )
    for path in (
        DOCS / "archive" / "v0.1.0-功能完成清单.md",
        DOCS / "archive" / "v0.2.0-功能完成清单.md",
    ):
        version = "0.1" if path.name.startswith("v0.1") else "0.2"
        original = path.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(original, 1):
            fields = line.strip("|").split("|")
            if (
                not line.startswith("|")
                or len(fields) < 3
                or set(fields[0].strip()) <= {"-", ":"}
            ):
                continue
            if fields[0].strip() in {"子项", "模块", "功能"}:
                continue
            # Preserve all scope and limitations from the archived checklists.
            yield (
                f"HIST-{version}-{number:02}",
                fields[0].strip(),
                "history",
                f"{path.relative_to(DOCS)}:{number}",
                "。".join(f.strip() for f in fields[1:]),
            )


def initialize():
    return {
        "schema_version": 1,
        "baseline_version": "0.2.0",
        "target_version": "1.0.0",
        "current_stage": "0.3.0",
        "current_work_item": "A1-01",
        "last_verified_commit": None,
        "stages": {version: "pending" for version in VERSIONS.values()},
        "work_items": {},
        "blocking_issues": [],
        "external_validation": [],
        "last_test_summary": {},
        "checkpoints": [],
        "next_action": "为元素独立控制预览与打印，并验证保存和 PDF/SVG/PNG 输出。",
    }


def load_progress():
    source = DEV / "progress.json"
    return (
        json.loads(source.read_text(encoding="utf-8"))
        if source.is_file()
        else initialize()
    )


def synchronize(progress):
    for key, title, stage, source, text in ledger():
        progress["work_items"].setdefault(
            key,
            {
                "name": title,
                "source": source,
                "target_stage": stage,
                "requirement": text,
                "acceptance": "按原要求检查输入、可达入口、实际输出、持久化及适用测试",
                "status": "pending",
                "dependencies": [],
                "implementation": [],
                "gui": [],
                "tests": [],
                "last_verification": "",
                "limitations": "",
                "blocks_release": stage != "history",
            },
        )


def save_progress(progress):
    write(
        DEV / "progress.json", json.dumps(progress, indent=2, ensure_ascii=False) + "\n"
    )
    rows = [
        "# 历史需求追踪矩阵",
        "",
        "主任务书与旧版功能清单的验收条目均保留在此。较细实现可作为独立子项记录。历史描述保留原来源。",
        "",
        "| ID | 阶段 | 来源 | 验收范围 | 状态 | 证据或限制 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for key, value in progress["work_items"].items():
        source, _, line = value["source"].partition(":")
        evidence = " · ".join(
            part for part in (value["last_verification"], value["limitations"]) if part
        )
        requirement = value["requirement"].replace("|", r"\|")
        rows.append(
            f"| {key} | {value['target_stage']} | [{source}:{line}](../{source}) | {requirement} | {value['status']} | {evidence.replace('|', '/')} |"
        )
    write(DEV / "requirements.md", "\n".join(rows) + "\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkpoint", type=Path)
    args = cli.parse_args()
    progress = load_progress()
    synchronize(progress)
    if args.checkpoint:
        update = json.loads(args.checkpoint.read_text(encoding="utf-8"))
        for key, value in update.pop("work_items", {}).items():
            if key not in progress["work_items"]:
                progress["work_items"][key] = {
                    "name": value["requirement"],
                    "source": "PRINT_STUDIO_MASTER_PLAN.md:1",
                    "target_stage": progress["current_stage"],
                    "acceptance": value["requirement"],
                    "dependencies": [],
                    "implementation": [],
                    "gui": [],
                    "tests": [],
                    "last_verification": "",
                    "limitations": "",
                    "blocks_release": True,
                }
            progress["work_items"][key].update(value)
        if checkpoint := update.pop("checkpoint", None):
            progress["checkpoints"].append({"at": timestamp(), **checkpoint})
        progress.update(update)
    save_progress(progress)
    last = progress["checkpoints"][-1] if progress["checkpoints"] else {}
    files = (
        "\n".join(f"- `{path}`" for path in last.get("files", []))
        or "- 初始化任务书及台账"
    )
    commands = "\n".join(last.get("commands", [])) or ".venv/bin/python -m pytest -q"
    write(
        DEV / "RESUME.md",
        f"""# 恢复 Print Studio 开发

- 目标阶段 {progress["current_stage"]}
- 当前工作项 {progress["current_work_item"]}
- 最近检查点 {last.get("name", "初始化")}
- 当前源码版本见 `printstudio/__init__.py`
- Git 检查点 {progress["last_verified_commit"] or "工作区没有 Git 元数据"}
- 最新验证 {progress["last_test_summary"].get("result", "等待基线验证")}

## 下一步

{progress["next_action"]}

## 最近修改

{files}

## 复验命令

```bash
{commands}
```

原项目目录没有 Git 元数据。旧版发行包和样例保留，可用来区分已有源码与本轮变更。检查[发布门槛](release-gates.md)、[需求矩阵](requirements.md)与[机器状态](progress.json)后继续执行。外部设备、平台和未完成软件项分别记录。
""",
    )


if __name__ == "__main__":
    main()
