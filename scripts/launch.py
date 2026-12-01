"""Check the selected interpreter before opening the desktop application."""

import json
import os
import shlex
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import signal


ROOT = Path(__file__).absolute().parents[1]


def print_install_command():
    if sys.platform == "win32":
        print(
            "Install project dependencies in the selected environment:", file=sys.stderr
        )
        print(f'  CMD: "{sys.executable}" -m pip install -e "{ROOT}"', file=sys.stderr)
        python, project = (
            str(path).replace("'", "''") for path in (sys.executable, ROOT)
        )
        print(
            f"  PowerShell: & '{python}' -m pip install -e '{project}'", file=sys.stderr
        )
    else:
        command = [sys.executable, "-m", "pip", "install", "-e", str(ROOT)]
        print(
            "Install project dependencies in the selected environment:", file=sys.stderr
        )
        print(f"  {shlex.join(command)}", file=sys.stderr)
    if find_spec("pip") is None:
        print("Install pip in the selected environment first.", file=sys.stderr)


def check_environment():
    if sys.version_info < (3, 11):
        print(
            f"Print Studio requires Python 3.11 or later. Found {sys.version.split()[0]} at {sys.executable}.",
            file=sys.stderr,
        )
        return False
    try:
        from printstudio.environment import dependencies
    except ModuleNotFoundError as error:
        package = (error.name or "unknown module").split(".", 1)[0]
        print(f"Print Studio: missing {package} in {sys.executable}.", file=sys.stderr)
        print_install_command()
        return False

    problems = [
        item
        for item in dependencies(include_optional=False, probe_imports=False)
        if item.status != "compatible"
    ]
    if problems:
        print(f"Print Studio environment: {sys.executable}", file=sys.stderr)
        for item in problems:
            version = item.version or "not installed"
            print(
                f"  {item.name}: {item.status.replace('_', ' ')} "
                f"({version}; requires {item.requirement})",
                file=sys.stderr,
            )
            if item.detail:
                print(f"    {item.detail}", file=sys.stderr)
        print_install_command()
        return False

    try:
        from printstudio.gui import Window  # noqa: F401
    except (ImportError, OSError) as error:
        print(
            f"Print Studio could not load its desktop libraries in {sys.executable}: {error}",
            file=sys.stderr,
        )
        return False
    return True


def run_application(arguments):
    sys.path.insert(0, str(ROOT))
    if sys.version_info < (3, 11):
        check_environment()
        return 1
    if arguments == ["--check"]:
        if not check_environment():
            return 1
        print(f"Print Studio environment ready: {sys.executable}")
        return 0
    from printstudio.__main__ import main as run_print_studio

    if not is_desktop_launch(arguments):
        return run_print_studio(arguments)

    if not check_environment():
        return 1
    ready_file = os.environ.get("PRINTSTUDIO_LAUNCH_READY")
    return run_print_studio(
        arguments, on_started=Path(ready_file).touch if ready_file else None
    )


def is_desktop_launch(arguments):
    return not arguments or (
        arguments[0] == "gui" and arguments[1:] not in (["--help"], ["-h"])
    )


def conda_executable():
    home = Path.home()
    names = ("miniconda3", "anaconda3", "miniforge3", "mambaforge")
    roots = [Path(sys.base_prefix), Path(sys.prefix), *(home / name for name in names)]
    if sys.platform == "win32" and os.environ.get("ProgramData"):
        roots.extend(Path(os.environ["ProgramData"]) / name for name in names)
    executable = "Scripts/conda.exe" if sys.platform == "win32" else "bin/conda"
    configured = os.environ.get("CONDA_EXE")
    if configured and Path(configured).is_file():
        return configured
    return shutil.which("conda.exe" if sys.platform == "win32" else "conda") or next(
        (str(root / executable) for root in roots if (root / executable).is_file()),
        None,
    )


def environment_choices():
    candidates = {}
    windows = sys.platform == "win32"
    python_name = "python.exe" if windows else "bin/python"
    venv_python = ROOT / ".venv" / ("Scripts/python.exe" if windows else "bin/python")
    conda = conda_executable()

    def add(label, prefix, command):
        candidates.setdefault(Path(prefix).resolve(), (label, str(prefix), command))

    named = os.environ.get("PRINTSTUDIO_CONDA_ENV")
    if named:
        command = (
            [conda, "run", "--no-capture-output", "--name", named, "python"]
            if conda
            else None
        )
        candidates["requested"] = (f"Conda {named}", named, command)
    active = os.environ.get("CONDA_PREFIX")
    if active:
        python = Path(active) / python_name
        add("Active Conda", active, [str(python)] if python.is_file() else None)
    add(
        "Project .venv",
        ROOT / ".venv",
        [str(venv_python)] if venv_python.is_file() else None,
    )
    return list(candidates.values()), conda


def list_conda(conda):
    if not conda:
        print(
            "Conda not found. Open a Conda-enabled terminal to list its environments.",
            file=sys.stderr,
        )
        return []
    try:
        result = subprocess.run(
            [conda, "env", "list", "--json"],
            capture_output=True,
            timeout=20,
            check=True,
        )
        prefixes = json.loads(result.stdout)["envs"]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as error:
        print(f"Could not list Conda environments: {error}", file=sys.stderr)
        return []
    python_name = "python.exe" if sys.platform == "win32" else "bin/python"
    return [
        (
            f"Conda {Path(prefix).name}",
            prefix,
            [conda, "run", "--no-capture-output", "--prefix", prefix, "python"]
            if (Path(prefix) / python_name).is_file()
            else None,
        )
        for prefix in prefixes
    ]


def watch_desktop(command, timeout=90):
    # Monitor in a separate process so a blocked Qt call cannot stop the deadline.
    with TemporaryDirectory(prefix="printstudio-launch-") as directory:
        ready = Path(directory) / "ready"
        env = dict(os.environ, PRINTSTUDIO_LAUNCH_READY=str(ready))
        with subprocess.Popen(
            command, env=env, start_new_session=sys.platform != "win32"
        ) as process:
            deadline = monotonic() + timeout
            try:
                while not ready.is_file():
                    if (status := process.poll()) is not None:
                        return status
                    if monotonic() >= deadline:
                        print(
                            f"Print Studio did not open a window within {timeout} seconds. / "
                            f"{timeout} 秒内未能打开窗口。",
                            file=sys.stderr,
                            flush=True,
                        )
                        stop_launch(process)
                        return 124
                    sleep(0.2)
                return process.wait()
            except KeyboardInterrupt:
                if process.poll() is None:
                    stop_launch(process)
                return 130


def stop_launch(process):
    if sys.platform == "win32":
        try:
            subprocess.run(
                ["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=8,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if process.poll() is None:
        process.kill()


def run_selected(candidate, arguments):
    label, prefix, command = candidate
    if not command:
        message = (
            f"Conda executable was not found for {label}. Open a Conda-enabled terminal."
            if label == f"Conda {prefix}"
            else f"{label} has no available Python: {prefix}"
        )
        print(message, file=sys.stderr)
        if label == "Project .venv":
            create = (
                "py -3.12 -m venv .venv"
                if sys.platform == "win32"
                else "python3 -m venv .venv"
            )
            print(
                f"Create the project environment with {create} from the project folder.",
                file=sys.stderr,
            )
        return 1
    try:
        invocation = [
            *command,
            "-B",
            str(Path(__file__).absolute()),
            "--run-selected",
            *arguments,
        ]
        if is_desktop_launch(arguments):
            print(f"Starting Print Studio / 正在启动 — {label} ({prefix})", flush=True)
            status = watch_desktop(invocation)
            if status not in (0, 124, 130):
                print(f"{label} exited with code {status}.", file=sys.stderr)
            return status
        return subprocess.call(invocation)
    except OSError as error:
        print(f"Unable to start {label}: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


def choose_environment(defaults, conda, arguments, status):
    if not sys.stdin.isatty():
        return status
    options = []
    seen = set()
    for candidate in (*defaults, *list_conda(conda)):
        _, prefix, command = candidate
        key = Path(prefix).resolve()
        if command and key not in seen:
            options.append(candidate)
            seen.add(key)
    if not options:
        print("No Python environments are available to select.", file=sys.stderr)
        return status
    while True:
        print("\nChoose a Print Studio environment / 选择启动环境")
        for index, (label, prefix, _) in enumerate(options, 1):
            print(f"  {index}. {label}  ({prefix})")
        print("  0. Exit / 退出", flush=True)
        try:
            choice = input("Enter a number / 输入编号: ").strip()
        except (EOFError, KeyboardInterrupt):
            return status
        if choice == "0":
            return status
        if choice not in {str(index) for index in range(1, len(options) + 1)}:
            print("Invalid choice / 无效编号")
            continue
        status = run_selected(options[int(choice) - 1], arguments)
        if status in (0, 130):
            return status


def main():
    arguments = sys.argv[1:]
    if arguments[:1] == ["--run-selected"]:
        return run_application(arguments[1:])
    defaults, conda = environment_choices()
    if arguments[:1] == ["--choose-env"]:
        if not sys.stdin.isatty():
            print("--choose-env requires an interactive terminal.", file=sys.stderr)
        return choose_environment(defaults, conda, arguments[1:], 1)
    status = run_selected(defaults[0], arguments)
    if status not in (0, 130) and is_desktop_launch(arguments):
        return choose_environment(
            defaults[1:] if os.environ.get("PRINTSTUDIO_CONDA_ENV") else defaults,
            conda,
            arguments,
            status,
        )
    return status


if __name__ == "__main__":
    raise SystemExit(main())
