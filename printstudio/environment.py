"""Inspect the running interpreter and plan narrowly scoped dependency repairs."""

from __future__ import annotations

import importlib
import importlib.metadata as metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

from . import __version__

# Keep this manifest available to frozen builds. A release test checks it against pyproject.
REQUIRED = (
    (
        "PySide6>=6.7,<7",
        "PySide6.QtWidgets",
        "界面、SVG、打印",
        "Interface, SVG, printing",
    ),
    ("PyMuPDF>=1.26,<2", "pymupdf", "PDF 与矢量", "PDF and vectors"),
    ("Pillow>=11.3,<14", "PIL.Image", "图像", "Images"),
    ("qrcode>=8,<9", "qrcode", "二维码", "QR codes"),
    ("openpyxl>=3.1,<4", "openpyxl", "电子表格", "Spreadsheets"),
    ("reportlab>=4,<5", "reportlab", "矢量与色彩输出", "Vector and color output"),
    ("markdown-it-py>=3,<5", "markdown_it", "Markdown 文档", "Markdown documents"),
    (
        "packaging>=24,<27",
        "packaging.requirements",
        "环境诊断",
        "Environment diagnostics",
    ),
)
OPTIONAL = (
    ("opencv-contrib-python-headless>=4.9,<5", "cv2", "视觉工具", "Vision tools"),
    ("rawpy>=0.24,<1", "rawpy", "RAW 导入", "RAW import"),
    ("pillow-heif>=0.20", "pillow_heif", "HEIF 导入", "HEIF import"),
    (
        "pywin32>=306; sys_platform == 'win32'",
        "win32com.client",
        "Office COM、WIA",
        "Office COM, WIA",
    ),
)


@dataclass(frozen=True)
class Dependency:
    name: str
    version: str
    requirement: str
    feature: tuple[str, str]
    required: bool
    status: str
    detail: str = ""
    source: str = ""
    kind: str = "python"


@dataclass(frozen=True)
class Change:
    name: str
    before: str
    after: str
    feature: tuple[str, str]
    sha256: str
    requires: tuple[str, ...] = ()


@dataclass(frozen=True)
class Plan:
    changes: tuple[Change, ...]
    fingerprint: dict
    interpreter: str
    target: str
    advanced: bool


def child(arguments, timeout=35, **kwargs):
    return subprocess.run(
        arguments,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        **kwargs,
    )


def python_command():
    return [sys.executable, "-I", "-B"]


def pip_command():
    return [
        *python_command(),
        "-m",
        "pip",
        "--isolated",
        "--disable-pip-version-check",
        "--no-input",
    ]


def installation_env():
    env = {
        key: val
        for key, val in os.environ.items()
        if not key.upper().startswith("PIP_")
    }
    env["PIP_CONFIG_FILE"] = os.devnull
    return env


def run_pip(*args, timeout=65):
    result = child([*pip_command(), *args], timeout, env=installation_env())
    if result.returncode:
        raise RuntimeError(result.stdout.strip())
    return result.stdout.strip()


def application_venv():
    """Allow writes only to the source checkout's own isolated .venv."""
    if getattr(sys, "frozen", False):
        return False
    root = Path(__file__).resolve().parent.parent
    prefix = Path(sys.prefix)
    if (
        not (root / "pyproject.toml").is_file()
        or prefix.resolve() == Path(sys.base_prefix).resolve()
    ):
        return False
    # Reject symlinked/shared environments and user/site-package redirection.
    if prefix.resolve() != root / ".venv":
        return False
    try:
        config = dict(
            (key.strip().lower(), value.strip().lower())
            for line in (prefix / "pyvenv.cfg").read_text(encoding="utf-8").splitlines()
            if "=" in line
            for key, value in [line.split("=", 1)]
        )
    except OSError:
        return False
    paths = sysconfig.get_paths()
    return config.get("include-system-site-packages") == "false" and all(
        Path(paths[key]).resolve().is_relative_to(prefix.resolve())
        for key in ("purelib", "platlib", "scripts", "data")
    )


def installed():
    return dict(
        sorted(
            (canonicalize_name(dist.metadata["Name"]), dist.version)
            for dist in metadata.distributions()
            if dist.metadata["Name"]
        )
    )


def environment_info():
    prefix = Path(sys.prefix)
    if getattr(sys, "frozen", False):
        kind = "frozen"
    elif (prefix / "conda-meta").is_dir():
        kind = "conda"
    elif sys.prefix != sys.base_prefix or hasattr(sys, "real_prefix"):
        try:
            cfg = (prefix / "pyvenv.cfg").read_text(encoding="utf-8").lower()
        except OSError:
            cfg = ""
        kind = (
            "virtualenv"
            if "virtualenv =" in cfg or hasattr(sys, "real_prefix")
            else "venv"
        )
    else:
        kind = "base"
    try:
        pip_version = metadata.version("pip") if kind != "frozen" else ""
    except metadata.PackageNotFoundError:
        pip_version = ""
    return {
        "system": platform.system(),
        "os_version": platform.platform(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "executable": sys.executable,
        "implementation": platform.python_implementation(),
        "prefix": sys.prefix,
        "base_prefix": sys.base_prefix,
        "environment": kind,
        "pip": pip_version,
        "manager": "conda" if kind == "conda" else ("pip" if pip_version else ""),
        "install_path": sysconfig.get_path("purelib"),
        "can_repair": application_venv(),
    }


def import_probe(module):
    if getattr(sys, "frozen", False):
        importlib.import_module(module)
        return ""
    result = child(
        [
            *python_command(),
            "-c",
            "import importlib,sys; importlib.import_module(sys.argv[1])",
            module,
        ]
    )
    return (
        (result.stdout.strip() or f"Interpreter exited {result.returncode}")
        if result.returncode
        else ""
    )


def dependencies(check=lambda: None, *, include_optional=True, probe_imports=True):
    rows = []
    groups = ((REQUIRED, True), (OPTIONAL, False))
    for entries, required in groups:
        if not required and not include_optional:
            continue
        for spec, module, zh, en in entries:
            check()
            requirement = Requirement(spec)
            if requirement.marker and not requirement.marker.evaluate():
                continue
            detail = ""
            try:
                version = metadata.version(requirement.name)
            except metadata.PackageNotFoundError:
                version = ""
            if not version and not getattr(sys, "frozen", False):
                status = "missing" if required else "optional_missing"
            else:
                try:
                    if probe_imports or not version:
                        detail = import_probe(module)
                except Exception as error:
                    detail = str(error)
                if detail:
                    status = "import_failed"
                elif not version:
                    status = "bundled"
                else:
                    try:
                        status = (
                            "compatible"
                            if Version(version) in requirement.specifier
                            else "incompatible"
                        )
                    except InvalidVersion:
                        status = "incompatible"
            rows.append(
                Dependency(
                    requirement.name,
                    version,
                    str(requirement.specifier),
                    (zh, en),
                    required,
                    status,
                    detail,
                    "https://pypi.org/project/" + requirement.name + "/",
                )
            )
    return rows


def external_dependencies():
    from .sources import office_engine

    office = office_engine()
    source = "https://www.libreoffice.org/download/download-libreoffice/"
    command = office
    if command and sys.platform == "win32":
        console = Path(command).with_suffix(".com")
        if console.is_file():
            command = str(console)
    status, version, detail = "external_missing", "", ""
    if command:
        detail = office
        try:
            probe = child([command, "--version"], 12)
            match = re.search(r"LibreOffice\s+([\d.]+)", probe.stdout)
            version = match[1] if match else ""
            status = "detected" if probe.returncode == 0 else "call_failed"
            if probe.returncode:
                detail += "\n" + probe.stdout.strip()
        except (OSError, subprocess.TimeoutExpired) as error:
            status, detail = "call_failed", str(error)
    rows = [
        Dependency(
            "LibreOffice",
            version,
            "",
            ("固定版式 Office 导入", "Fixed-layout Office import"),
            False,
            status,
            detail,
            source,
            "external",
        )
    ]
    if sys.platform == "win32":
        from winreg import HKEY_CLASSES_ROOT, OpenKey

        programs = []
        for name in ("Word", "Excel", "PowerPoint"):
            try:
                with OpenKey(HKEY_CLASSES_ROOT, f"{name}.Application\\CLSID"):
                    programs.append(name)
            except OSError:
                continue
        rows.append(
            Dependency(
                "Microsoft Office",
                "",
                "",
                ("Office COM 回退", "Office COM fallback"),
                False,
                "detected" if programs else "external_missing",
                ", ".join(programs),
                "https://support.microsoft.com/office",
                "external",
            )
        )
    else:
        for name, zh, en, source in (
            (
                "lpstat",
                "CUPS 打印队列",
                "CUPS print queue",
                "https://openprinting.github.io/cups/",
            ),
            (
                "scanimage",
                "SANE 扫描",
                "SANE scanning",
                "https://www.sane-project.org/",
            ),
        ):
            path = shutil.which(name)
            rows.append(
                Dependency(
                    name,
                    "",
                    "",
                    (zh, en),
                    False,
                    "detected" if path else "external_missing",
                    path or "",
                    source,
                    "external",
                )
            )
    return rows


def require_install_environment():
    if not application_venv():
        raise ValueError(
            "Use the project’s isolated .venv to install dependencies / "
            "请使用项目专属且隔离的 .venv 安装依赖"
        )
    run_pip("--version")


def resolver_requirements(candidates, before):
    requirements = [item.name + item.requirement for item in candidates.values()]
    for spec, *_ in (*REQUIRED, *OPTIONAL):
        rule = Requirement(spec)
        key = canonicalize_name(rule.name)
        if (
            key not in before
            or key in candidates
            or (rule.marker and not rule.marker.evaluate())
        ):
            continue
        try:
            if Version(before[key]) in rule.specifier:
                requirements.append(f"{rule.name}=={before[key]}")
        except InvalidVersion:
            continue
    return requirements


def validate_dependencies(before, changes):
    updates = {canonicalize_name(change.name): change for change in changes}
    expected = before | {name: change.after for name, change in updates.items()}
    relationships = {
        canonicalize_name(dist.metadata["Name"]): dist.requires or ()
        for dist in metadata.distributions()
        if dist.metadata["Name"]
    }
    relationships.update((name, change.requires) for name, change in updates.items())
    for name, specs in relationships.items():
        for spec in specs:
            requirement = Requirement(spec)
            if requirement.marker and not requirement.marker.evaluate({"extra": ""}):
                continue
            dependency = canonicalize_name(requirement.name)
            if name not in updates and dependency not in updates:
                continue
            version = expected.get(dependency)
            if not version or Version(version) not in requirement.specifier:
                raise ValueError(
                    f"{name} requires {requirement}; planned {dependency}={version or 'missing'} / 依赖冲突"
                )


def resolve_plan(advanced=False, check=lambda: None):
    require_install_environment()
    before = installed()
    allowed = {"missing"}
    if advanced:
        allowed.update({"incompatible", "optional_missing"})
    candidates = {
        canonicalize_name(item.name): item
        for item in dependencies(check)
        if item.status in allowed
    }
    changes = []
    if candidates:
        # A successful resolver run checks connectivity and wheel availability without writing to site-packages.
        with tempfile.TemporaryDirectory(prefix="printstudio-plan-") as directory:
            report = Path(directory) / "pip.json"
            run_pip(
                "install",
                "--dry-run",
                "--no-cache-dir",
                "--only-binary=:all:",
                "--timeout",
                "12",
                "--retries",
                "1",
                "--report",
                str(report),
                *resolver_requirements(candidates, before),
                timeout=120,
            )
            result = json.loads(report.read_text(encoding="utf-8"))
        for row in result["install"]:
            package = row["metadata"]
            name = canonicalize_name(package["name"])
            current = before.get(name, "")
            if current and not advanced:
                raise ValueError(
                    f"{package['name']} {current} → {package['version']}. "
                    "Use Advanced repair to review this change / 请在高级修复中检查此版本变更"
                )
            download = row["download_info"]
            sha256 = (
                download.get("archive_info", {}).get("hashes", {}).get("sha256", "")
            )
            if urlsplit(download["url"]).scheme != "https" or not re.fullmatch(
                "[a-f0-9]{64}", sha256
            ):
                raise ValueError(
                    f"Resolver did not provide a verifiable wheel / 无法验证安装包: {name}"
                )
            item = candidates.get(name)
            changes.append(
                Change(
                    package["name"],
                    current,
                    package["version"],
                    item.feature if item else ("传递依赖", "Transitive dependency"),
                    sha256,
                    tuple(package.get("requires_dist") or ()),
                )
            )
        validate_dependencies(before, changes)
    if installed() != before:
        raise ValueError("Environment changed while planning / 生成计划期间环境已改变")
    return Plan(
        tuple(changes), before, sys.executable, sysconfig.get_path("purelib"), advanced
    )


@contextmanager
def repair_lock():
    lock = Path(sys.prefix) / ".printstudio-repair.lock"
    try:
        with lock.open("x", encoding="utf-8") as stream:
            stream.write(str(os.getpid()))
    except FileExistsError as error:
        raise RuntimeError(
            f"Another repair is active or left an interrupted lock: {lock} / "
            "环境修复正在运行，或上次中断留下了锁文件"
        ) from error
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def execute_plan(
    plan, log, emit=lambda _: None, progress=lambda _: None, *, confirmed=False
):
    if not confirmed or not plan.changes:
        raise ValueError("A nonempty confirmed plan is required / 需要已确认的安装计划")
    require_install_environment()
    with repair_lock():
        apply_plan(plan, log, emit, progress)


def apply_plan(plan, log, emit, progress):
    if (
        plan.interpreter != sys.executable
        or plan.target != sysconfig.get_path("purelib")
        or installed() != plan.fingerprint
        or (not plan.advanced and any(item.before for item in plan.changes))
    ):
        raise ValueError(
            "The installation plan has changed. Recheck before continuing / 请重新检测并生成计划"
        )

    validate_dependencies(plan.fingerprint, plan.changes)
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("x", encoding="utf-8") as stream:

        def record(line):
            stream.write(line + "\n")
            stream.flush()
            emit(line)

        record(
            json.dumps(
                {"at": datetime.now(UTC).isoformat(), "plan": asdict(plan)},
                ensure_ascii=False,
            )
        )
        try:
            with tempfile.TemporaryDirectory(prefix="printstudio-wheels-") as directory:
                folder = Path(directory)
                requirements = folder / "requirements.txt"
                requirements.write_text(
                    "\n".join(
                        f"{row.name}=={row.after} --hash=sha256:{row.sha256}"
                        for row in plan.changes
                    ),
                    encoding="utf-8",
                )
                for row in plan.changes:
                    record(f"{row.name} {row.before or '∅'} → {row.after}")
                common = [
                    "--no-deps",
                    "--require-hashes",
                    "--only-binary=:all:",
                    "-r",
                    str(requirements),
                ]
                record(
                    run_pip(
                        "download",
                        "--no-cache-dir",
                        "--timeout",
                        "12",
                        "--retries",
                        "1",
                        "--dest",
                        str(folder),
                        *common,
                        timeout=180,
                    )
                )
                progress(35)
                if installed() != plan.fingerprint:
                    raise ValueError(
                        "Environment changed during wheel download / 下载期间环境已改变"
                    )
                command = [
                    *pip_command(),
                    "install",
                    "--no-index",
                    "--find-links",
                    str(folder),
                    "--progress-bar",
                    "off",
                    *common,
                ]
                # Output is streamed from one dependency-ordered pip operation.
                with subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=installation_env(),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                ) as process:
                    from threading import Timer

                    deadline = Timer(180, process.kill)
                    deadline.start()
                    try:
                        for line in process.stdout:
                            record(line.rstrip())
                        if process.wait():
                            raise RuntimeError(
                                "pip installation failed or timed out / pip 安装失败或超时"
                            )
                    finally:
                        deadline.cancel()
            progress(80)
            after = installed()
            expected = dict(plan.fingerprint)
            expected.update(
                (canonicalize_name(row.name), row.after) for row in plan.changes
            )
            if after != expected:
                raise RuntimeError(
                    "Installed versions differ from the approved plan / 安装结果与已确认计划不符"
                )
            record(run_pip("check"))
            after_import = dependencies()
            record(
                json.dumps(
                    {"verified": [asdict(row) for row in after_import]},
                    ensure_ascii=False,
                )
            )
            changed = {canonicalize_name(row.name) for row in plan.changes}
            if any(
                canonicalize_name(row.name) in changed and row.status != "compatible"
                for row in after_import
            ):
                raise RuntimeError(
                    "Dependency import or version verification failed / 依赖导入或版本验证失败"
                )
            progress(100)
        except Exception as error:
            record(
                f"{error}\nReview the log and rerun diagnostics before further changes / 请查看日志并重新诊断"
            )
            raise
        finally:
            record(json.dumps({"after": installed()}, ensure_ascii=False))


def report(dependency_rows, checks):
    return {
        "application": "Print Studio",
        "version": __version__,
        "generated_at": datetime.now(UTC).isoformat(),
        "environment": environment_info(),
        "installed": installed(),
        "dependencies": [asdict(row) for row in dependency_rows],
        "checks": checks,
    }
