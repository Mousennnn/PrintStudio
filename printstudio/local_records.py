"""Portable local preferences and user-supplied hardware evidence."""

from __future__ import annotations

import json
import math
import platform
from datetime import UTC, datetime
from pathlib import Path

from .settings import FIELDS, SettingsManager
from .storage import atomic_target

DICT_KEYS = {"affine_profiles", "calibration_profiles", "workflow/graph"}
LIST_KEYS = {"presets", "workflow"}
PREFERENCES = (
    DICT_KEYS
    | LIST_KEYS
    | {
        "theme",
        "language",
        "favorite_presets",
        "workspace/smart_snap",
    }
)
HARDWARE_SCENARIOS = (
    ("a4", "A4 实际尺寸与可打印边距", "A4 dimensions and printable margins"),
    ("photo", "照片纸实际尺寸与无边距", "Photo stock and borderless area"),
    ("color", "彩色或灰度测试页", "Color or gray test sheet"),
    ("duplex_manual", "手动双面及对位", "Manual duplex and registration"),
    ("duplex_auto", "自动双面及对位", "Automatic duplex and registration"),
    ("mixed", "混合尺寸及换纸", "Mixed paper and stock changes"),
    ("calibration", "校准前后测量", "Before and after calibration"),
    ("network", "系统网络打印队列", "System network print queue"),
    ("scan", "平板、多页扫描及 OCR", "Flatbed, multipage scanning and OCR"),
)


def export_preferences(settings):
    manager = SettingsManager(settings)
    return {
        "kind": "printstudio-preferences",
        "version": 1,
        "preferences": {
            key: (manager.get(key) if key in FIELDS else settings.value(key))
            for key in settings.allKeys()
            if key in PREFERENCES or key in FIELDS or key.startswith("shortcut/")
        },
    }


def validate_preferences(document):
    if (
        not isinstance(document, dict)
        or document.get("kind") != "printstudio-preferences"
        or document.get("version") != 1
        or not isinstance(document.get("preferences"), dict)
    ):
        raise ValueError("Invalid preferences backup / 设置备份无效")
    preferences = {}
    for key, value in document["preferences"].items():
        allowed = False
        if key in DICT_KEYS or key in LIST_KEYS:
            try:
                parsed = json.loads(value) if isinstance(value, str) else None
            except json.JSONDecodeError:
                parsed = None
            allowed = isinstance(parsed, dict if key in DICT_KEYS else list)
            if allowed and key == "workflow/graph" and parsed.get("nodes"):
                from .workflow_graph import graph

                graph(parsed)
        elif key == "favorite_presets":
            allowed = isinstance(value, list) and all(isinstance(x, str) for x in value)
        elif key in FIELDS:
            try:
                value = FIELDS[key].validate(value, stored=True)
                allowed = True
            except ValueError:
                pass
        elif key.startswith("shortcut/"):
            allowed = isinstance(value, str) and len(value) <= 100
        if not allowed:
            raise ValueError(f"Unsupported preference / 设置项无效或不允许: {key}")
        preferences[key] = value
    return preferences


def restore_preferences(settings, document):
    for key, value in validate_preferences(document).items():
        settings.setValue(key, value)
    settings.sync()


def hardware_record(fields, measurements=()):
    fields = dict(fields)
    device = fields.get("device", "").strip()
    driver = fields.get("driver", "").strip()
    if not device or not driver:
        raise ValueError("Enter device and driver / 请填写设备及驱动或扫描后端")
    if fields.get("scenario") not in {key for key, _, _ in HARDWARE_SCENARIOS}:
        raise ValueError("Choose a known test / 请选择有效的测试")
    if fields.get("outcome") not in {"observed-pass", "observed-fail", "not-tested"}:
        raise ValueError("Choose a test result / 请选择测试结果")
    if any(not math.isfinite(value) for value in measurements):
        raise ValueError("Use finite millimeter readings / 测量值须为有限毫米数")
    return {
        "kind": "printstudio-hardware-observation",
        "version": 1,
        "reported_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "system": platform.platform(),
        "source": "user-entered",
        **{
            key: fields.get(key, "")
            for key in (
                "device",
                "driver",
                "scenario",
                "outcome",
                "stock",
                "quality",
                "notes",
            )
        },
        "readings_mm": list(measurements),
    }


def write_record(path, document):
    with atomic_target(path) as target:
        target.write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


def read_record(path):
    path = Path(path)
    if path.stat().st_size > 8 * 1024**2:
        raise ValueError("Backup exceeds 8 MiB / 备份文件超过 8 MiB")
    return json.loads(path.read_text(encoding="utf-8"))
