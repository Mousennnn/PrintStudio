"""Local scanner adapters. SANE discovers real devices; file fixtures use the same consumer."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

from PIL import Image


@dataclass(frozen=True)
class Scanner:
    id: str
    name: str


def execute(arguments, check=lambda: None, timeout=60, stdout=subprocess.PIPE):
    process = subprocess.Popen(arguments, stdout=stdout, stderr=subprocess.PIPE)
    start = monotonic()
    try:
        while True:
            check()
            if monotonic() - start > timeout:
                raise TimeoutError("Scanner took too long / 扫描设备响应超时")
            try:
                data, errors = process.communicate(timeout=0.15)
            except subprocess.TimeoutExpired:
                continue
            if process.returncode:
                detail = errors.decode(errors="replace").strip()
                raise OSError(detail or "Local scanning failed / 本地扫描失败")
            return data or b""
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()


class Sane:
    def __init__(self, command=None):
        self.command = command or shutil.which("scanimage")

    def command_line(self, *args):
        if not self.command:
            raise OSError("SANE scanimage is unavailable / 本机没有 SANE scanimage")
        command = (
            self.command
            if isinstance(self.command, (list, tuple))
            else [str(self.command)]
        )
        return [*command, *args]

    def discover(self, check=lambda: None):
        value = execute(
            self.command_line("--formatted-device-list=%d|%v|%m%n"), check, 20
        )
        result = []
        for line in value.decode(errors="replace").splitlines():
            parts = line.split("|")
            if len(parts) == 3 and parts[0]:
                result.append(
                    Scanner(
                        parts[0],
                        " ".join(item.strip() for item in parts[1:] if item.strip())
                        or parts[0],
                    )
                )
        return result

    def capabilities(self, device, check=lambda: None):
        value = execute(self.command_line("--device-name", device, "--help"), check, 20)
        result = {}
        for line in value.decode(errors="replace").splitlines():
            match = re.match(r"\s*--(source|mode|resolution)\s+(.+?)\s+\[", line)
            if not match or "inactive" in line.lower():
                continue
            key, choices = match.groups()
            if key == "resolution":
                raw = choices.replace("dpi", "").strip()
                if ".." in raw:
                    bounds = re.match(r"(\d+)\.\.(\d+)", raw)
                    if bounds:
                        low, high = map(int, bounds.groups())
                        result["dpi_range"] = (low, high)
                    continue
                result[key] = [
                    int(value) for value in raw.split("|") if value.isdigit()
                ]
            else:
                result[key] = [
                    item.strip() for item in choices.split("|") if item.strip()
                ]
        return result

    def scan(
        self,
        device,
        folder,
        *,
        dpi=None,
        mode=None,
        source=None,
        pages=1,
        check=lambda: None,
    ):
        if not 1 <= pages <= 250:
            raise ValueError("Scan count must be 1–250 / 扫描页数应在 1–250 之间")
        caps = self.capabilities(device, check)
        arguments = self.command_line("--device-name", device, "--format=tiff")
        for key, value in (("mode", mode), ("source", source), ("resolution", dpi)):
            if value is None:
                continue
            allowed = caps.get(key, [])
            lower, upper = caps.get("dpi_range", (1, 0))
            if value not in allowed and not (
                key == "resolution" and lower <= value <= upper
            ):
                raise ValueError(
                    f"Unsupported scan option / 扫描仪不支持: {key}={value}"
                )
            arguments += [f"--{key}", str(value)]
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        if pages == 1:
            target = folder / "scan-001.tiff"
            with target.open("wb") as stream:
                execute(arguments, check, 180, stdout=stream)
            outputs = [target]
        else:
            arguments += [
                f"--batch={folder / 'scan-%03d.tiff'}",
                f"--batch-count={pages}",
            ]
            execute(arguments, check, 180 * pages)
            outputs = sorted(folder.glob("scan-*.tiff"))
        if not outputs:
            raise OSError("Scanner produced no files / 扫描仪未输出图像")
        for item in outputs:
            check()
            with Image.open(item) as image:
                image.verify()
        return outputs


def clone_scan_outputs(paths, destination, *, dpi=None, check=lambda: None):
    from .storage import atomic_target

    outputs = []
    for i, item in enumerate(paths, 1):
        check()
        target = Path(destination) / f"scan-{i:03d}.tiff"
        with atomic_target(target) as staged, Image.open(item) as image:
            image.save(
                staged,
                compression="tiff_deflate",
                dpi=(dpi, dpi) if dpi else image.info.get("dpi", (300, 300)),
            )
        outputs.append(target)
    return outputs


class Wia:
    """Windows Image Acquisition through local COM, with explicit property discovery."""

    def discover(self, check=lambda: None):
        with self.manager() as manager:
            collection = manager.DeviceInfos
            result = []
            for index in range(1, collection.Count + 1):
                check()
                device = collection.Item(index)
                if device.Type == 1:
                    details = self.properties(device.Properties)
                    name = (
                        str(details[7].Value) if 7 in details else str(device.DeviceID)
                    )
                    result.append(Scanner(str(device.DeviceID), name))
            return result

    @staticmethod
    def properties(collection):
        return {int(prop.PropertyID): prop for prop in collection}

    @staticmethod
    def manager():
        from contextlib import contextmanager

        @contextmanager
        def session():
            try:
                import pythoncom
                from win32com.client import Dispatch
            except ImportError as error:
                raise OSError(
                    "Install the office extra for Windows WIA / Windows WIA 需要 pywin32"
                ) from error
            pythoncom.CoInitialize()
            try:
                yield Dispatch("WIA.DeviceManager")
            finally:
                pythoncom.CoUninitialize()

        return session()

    @staticmethod
    def connect(manager, device):
        return manager.DeviceInfos.Item(device).Connect()

    @staticmethod
    def list_values(prop):
        if prop.SubType != 2:
            return []
        return list(prop.SubTypeValues)

    def capabilities(self, device, check=lambda: None):
        check()
        with self.manager() as manager:
            scan = self.connect(manager, device)
            item = scan.Items.Item(1)
            settings = self.properties(item.Properties)
            capabilities = {}
            if (
                6147 in settings
                and 6148 in settings
                and not settings[6147].IsReadOnly
                and not settings[6148].IsReadOnly
            ):
                x, y = settings[6147], settings[6148]
                if x.SubType == 1 and y.SubType == 1:
                    lower, upper = (
                        max(x.SubTypeMin, y.SubTypeMin),
                        min(x.SubTypeMax, y.SubTypeMax),
                    )
                    if lower <= upper:
                        capabilities["dpi_range"] = (lower, upper)
                else:
                    capabilities["resolution"] = sorted(
                        set(self.list_values(x)) & set(self.list_values(y))
                    )
            return capabilities

    def scan(
        self,
        device,
        folder,
        *,
        dpi=None,
        mode=None,
        source=None,
        pages=1,
        check=lambda: None,
    ):
        if pages != 1 or mode is not None or source is not None:
            raise ValueError(
                "WIA uses the device's default source and color for one page / WIA 使用设备默认来源和色彩进行单页扫描"
            )
        check()
        with self.manager() as manager:
            scan = self.connect(manager, device)
            item = scan.Items.Item(1)
            settings = self.properties(item.Properties)
            if dpi is not None:
                for identifier in (6147, 6148):
                    if identifier not in settings or settings[identifier].IsReadOnly:
                        raise ValueError(
                            "WIA resolution is fixed / WIA 设备分辨率不可调"
                        )
                    settings[identifier].Value = dpi
            data = item.Transfer()
            folder = Path(folder)
            folder.mkdir(parents=True, exist_ok=True)
            suffix = str(data.FileExtension).lower()
            if not re.fullmatch(r"[a-z0-9]{2,6}", suffix):
                suffix = "bmp"
            target = folder / f"scan-001.{suffix}"
            data.SaveFile(str(target))
        check()
        with Image.open(target) as image:
            image.verify()
        return [target]


def system_scanner():
    import sys

    return Wia() if sys.platform == "win32" else Sane()
