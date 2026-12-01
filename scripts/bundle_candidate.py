"""Bundle locally built Linux onedir, dependency notices and current source."""

import argparse
import hashlib
import json
import platform
import sys
import tarfile
import tomllib
from importlib import metadata
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from printstudio import __version__

ROOT = Path(__file__).resolve().parents[1]
LABEL = "PrintStudio-" + __version__.replace("rc", "-rc.")


def source_files():
    for name in (
        "main.py",
        "start-printstudio.cmd",
        "start-printstudio.sh",
        "AGENTS.md",
        "README.md",
        "LICENSE",
        "CHANGELOG.md",
        "MANIFEST.in",
        ".gitignore",
        "pyproject.toml",
        "uv.lock",
    ):
        yield ROOT / name
    for folder in (
        "printstudio",
        "packaging",
        "scripts",
        "examples",
        "tests",
        "docs",
        ".github",
    ):
        for path in sorted((ROOT / folder).rglob("*")):
            if "__pycache__" in path.parts or path.is_relative_to(
                ROOT / "examples/output"
            ):
                continue
            if path.is_file():
                yield path


def inventory():
    records = []
    locked = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    for pkg in locked:
        name, version = pkg["name"], pkg["version"]
        entry = {"name": name, "version": version}
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            entry["installed"] = False
        else:
            entry.update(
                installed=True,
                installed_version=dist.version,
                license=dist.metadata.get("License-Expression")
                or dist.metadata.get("License", "").split("\n")[0],
            )
        records.append(entry)
    return {
        "application": __version__,
        "python": sys.version,
        "platform": platform.platform(),
        "scope": "Locked Python distributions and build environment. System and vendored native libraries require separate license review.",
        "packages": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--linux-onedir", type=Path, required=True)
    args = parser.parse_args()
    if not (args.linux_onedir / "PrintStudio").is_file():
        parser.error("Missing native PrintStudio executable")
    dest = ROOT / "dist"
    dest.mkdir(exist_ok=True)
    sbom = dest / f"{LABEL}-inventory.json"
    sbom.write_text(json.dumps(inventory(), indent=2, ensure_ascii=False) + "\n")
    components = []
    for path in sorted(args.linux_onedir.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                continue
            stream.seek(0)
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        components.append(
            {
                "type": "file",
                "name": path.relative_to(args.linux_onedir).as_posix(),
                "hashes": [{"alg": "SHA-256", "content": digest}],
            }
        )
    bom = dest / f"{LABEL}-linux.cdx.json"
    bom.write_text(
        json.dumps(
            {
                "bomFormat": "CycloneDX",
                "specVersion": "1.5",
                "version": 1,
                "metadata": {
                    "component": {
                        "type": "application",
                        "name": "Print Studio",
                        "version": __version__,
                    }
                },
                "components": components,
            },
            indent=2,
        )
        + "\n"
    )
    source = dest / f"{LABEL}-source.zip"
    with ZipFile(source, "w", ZIP_DEFLATED) as archive:
        for path in source_files():
            archive.write(path, "PrintStudio/" + path.relative_to(ROOT).as_posix())
    binary = dest / f"{LABEL}-linux-{platform.machine()}.tar.gz"
    with tarfile.open(binary, "w:gz", compresslevel=4) as archive:
        archive.add(args.linux_onedir, "PrintStudio")
        for file in (
            ROOT / "LICENSE",
            ROOT / "README.md",
            ROOT / "docs/第三方依赖.md",
            sbom,
            bom,
            ROOT / "packaging/printstudio.desktop",
            ROOT / "packaging/printstudio.png",
        ):
            archive.add(file, "PrintStudio/" + file.name)
        for dist in metadata.distributions():
            for file in dist.files or ():
                if ".dist-info" in str(file) and (
                    "/licenses/" in str(file)
                    or file.name.upper().startswith(("LICENSE", "NOTICE", "COPYING"))
                ):
                    path = dist.locate_file(file)
                    if path.is_file():
                        archive.add(
                            path, "PrintStudio/notices/" + str(file), recursive=False
                        )
    sums = []
    for artifact in (source, binary, sbom, bom):
        with artifact.open("rb") as stream:
            sums.append(
                hashlib.file_digest(stream, "sha256").hexdigest() + "  " + artifact.name
            )
    (dest / f"{LABEL}-SHA256SUMS.txt").write_text("\n".join(sums) + "\n")


if __name__ == "__main__":
    main()
