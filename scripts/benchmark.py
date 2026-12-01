"""Measure PDF imposition and a 1200 DPI A4 export on the local machine."""

import argparse
import cProfile
import hashlib
import json
import math
import platform
import statistics
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import pymupdf as pdf

from printstudio.layout import grid
from printstudio.model import Page, Project
from printstudio.render import export_images, export_pdf
from printstudio.sources import inspect
from printstudio.storage import load

ROOT = Path(__file__).resolve().parents[1]


def peak_rss_mib():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class ProcessCounters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        current = ctypes.windll.kernel32.GetCurrentProcess
        current.restype = wintypes.HANDLE
        counters = ProcessCounters()
        counters.cb = ctypes.sizeof(counters)
        query = ctypes.windll.psapi.GetProcessMemoryInfo
        query.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ProcessCounters),
            wintypes.DWORD,
        ]
        if not query(current(), ctypes.byref(counters), counters.cb):
            raise ctypes.WinError()
        return counters.PeakWorkingSetSize / 1024**2

    import resource

    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / (1024**2 if sys.platform == "darwin" else 1024)


def create_input(destination):
    with pdf.open() as document:
        for index in range(310):
            page = document.new_page(width=400, height=550)
            page.insert_text((32, 42), f"Benchmark page {index + 1}")
        document.save(destination)


def measure_round(inputs, project_path, folder):
    start = perf_counter()
    assets = inspect(inputs, folder)
    imposed = folder / "imposed.pdf"
    export_pdf(Project(grid(assets, Page(), 2, 2), assets), imposed)
    imposition = perf_counter() - start

    start = perf_counter()
    project = load(project_path, folder / "cache")
    png = folder / "a4.png"
    export_images(project, png, [1], 1200)
    raster = perf_counter() - start

    with pdf.open(imposed) as result:
        if len(result) != 78:
            raise RuntimeError(f"Expected 78 imposed sheets, got {len(result)}")
    with png.open("rb") as stream:
        stream.seek(16)
        size = struct.unpack(">II", stream.read(8))
        if size != (14032, 9922):
            raise RuntimeError(f"Unexpected 1200 DPI dimensions: {size}")
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {
        "imposition_s": imposition,
        "raster_s": raster,
        "png_dimensions": size,
        "png_bytes": png.stat().st_size,
        "png_sha256": digest,
    }


def summary(rounds, key):
    values = [item[key] for item in rounds]
    return {
        "median": statistics.median(values),
        "p95": sorted(values)[math.ceil(0.95 * len(values)) - 1],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warmups", type=int, default=2)
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument(
        "--project", type=Path, default=ROOT / "examples" / "Field Notes.printstudio"
    )
    parser.add_argument(
        "--profile",
        type=Path,
        help="Record one additional round outside the measurements",
    )
    args = parser.parse_args()
    if args.warmups < 0 or args.runs < 1:
        parser.error("warmups must be >= 0 and runs must be >= 1")

    with TemporaryDirectory(prefix="printstudio-benchmark-") as directory:
        root = Path(directory)
        inputs = root / "310-pages.pdf"
        create_input(inputs)
        rounds = []
        for index in range(args.warmups + args.runs):
            folder = root / str(index)
            folder.mkdir()
            sample = measure_round(inputs, args.project, folder)
            if index >= args.warmups:
                rounds.append(sample)
        if len({sample["png_sha256"] for sample in rounds}) != 1:
            raise RuntimeError("PNG output changed between measured rounds")
        report = {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "pymupdf": pdf.VersionBind,
            "warmups": args.warmups,
            "p95_method": "nearest rank",
            "peak_process_rss_mib": peak_rss_mib(),
            "imposition_s": summary(rounds, "imposition_s"),
            "raster_s": summary(rounds, "raster_s"),
            "rounds": rounds,
        }
        print(json.dumps(report, indent=2))
        if args.profile:
            folder = root / "profile"
            folder.mkdir()
            profile = cProfile.Profile()
            profile.runcall(measure_round, inputs, args.project, folder)
            profile.dump_stats(str(args.profile))


if __name__ == "__main__":
    main()
