from __future__ import annotations

import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from .model import Project


@contextmanager
def atomic_target(destination, overwrite=False):
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".printstudio-", dir=path.parent) as temp:
        staged = Path(temp) / path.name
        yield staged
        if not overwrite:
            # Reserve the name exclusively even if another process creates it during export.
            with path.open("xb"):
                pass
        try:
            os.replace(staged, path)
        except OSError:
            if not overwrite:
                path.unlink(missing_ok=True)
            raise


MAX_MEMBER = 2 * 1024**3
MAX_ARCHIVE = 16 * 1024**3
MAX_MANIFEST = 64 * 1024**2


def archive_limits(archive):
    if sum(item.file_size for item in archive.infolist()) > MAX_ARCHIVE:
        raise ValueError(
            "Archive exceeds 16 GiB uncompressed / 压缩包解压体积超过 16 GiB"
        )


def sha256_file(path, check=lambda: None):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            check()
            digest.update(chunk)
    return digest.hexdigest()


def save(project, destination, *, package=None, overwrite=False, check=lambda: None):
    destination = Path(destination).resolve()
    data = project.data()
    if package is None and overwrite and destination.is_file():
        with ZipFile(destination) as previous:
            old = json.loads(previous.read("project.json"))
            package = old.get("portable", False) or any(
                asset.get("embedded") for asset in old["assets"]
            )
    data["portable"] = bool(package)
    with (
        atomic_target(destination, overwrite) as staged,
        ZipFile(staged, "w", ZIP_DEFLATED) as archive,
    ):
        entries = {}
        contents = {}
        for asset, record in zip(project.assets, data["assets"]):
            check()
            if asset.original:
                record["original"] = relative(asset.original, destination.parent)
            source = Path(asset.path).resolve()
            if package and source.is_file():
                if source not in entries:
                    digest = sha256_file(source, check)
                    key = (digest, source.suffix.lower())
                    if key not in contents:
                        name = f"assets/{len(contents):06d}{key[1]}"
                        archive.write(source, name)
                        contents[key] = name
                    entries[source] = contents[key], digest
                record["path"], record["sha256"] = entries[source]
                record["embedded"] = True
                record["original"] = ""
            else:
                record["path"] = relative(source, destination.parent)
        check()
        archive.writestr("project.json", json.dumps(data, ensure_ascii=False, indent=2))


def relative(path, base):
    try:
        return os.path.relpath(path, base)
    except ValueError:  # Windows paths on different volumes
        return str(path)


def extract_to_cache(archive, name, folder, expected="", check=lambda: None):
    entry = archive.getinfo(name)
    if entry.is_dir() or entry.file_size > MAX_MEMBER:
        raise ValueError(f"Invalid asset / 无效素材: {name}")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".asset-", dir=folder) as temp:
        staged = Path(temp) / "content"
        digest = hashlib.sha256()
        with archive.open(entry) as source, staged.open("wb") as output:
            while chunk := source.read(1024 * 1024):
                check()
                digest.update(chunk)
                output.write(chunk)
        actual = digest.hexdigest()
        if expected and actual != expected:
            raise ValueError(f"Asset checksum does not match / 素材校验失败: {name}")
        target = folder / (actual + Path(name).suffix.lower())
        if target.exists() and sha256_file(target, check) != actual:
            os.replace(staged, target)
        if not target.exists():
            os.replace(staged, target)
    return target


def load(source, cache, check=lambda: None) -> Project:
    source = Path(source).resolve()
    with ZipFile(source) as archive:
        archive_limits(archive)
        if archive.getinfo("project.json").file_size > MAX_MANIFEST:
            raise ValueError("Project manifest exceeds 64 MiB / 项目清单超过 64 MiB")
        data = json.loads(archive.read("project.json"))
        resolved = {}
        for entry in data["assets"]:
            check()
            if entry.get("original"):
                entry["original"] = str((source.parent / entry["original"]).resolve())
            if entry.pop("embedded", False):
                name = entry["path"]
                key = (name, entry.get("sha256", ""))
                if key not in resolved:
                    resolved[key] = str(
                        extract_to_cache(archive, name, cache, key[1], check)
                    )
                entry["path"] = resolved[key]
            else:
                entry["path"] = str((source.parent / entry["path"]).resolve())
    return Project.from_data(data)
