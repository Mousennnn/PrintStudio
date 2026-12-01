from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from dataclasses import asdict
from pathlib import Path
from threading import Lock

from .storage import atomic_target


class PreviewCache:
    def __init__(self, folder, memory=24 * 1024**2, disk=96 * 1024**2):
        self.folder = Path(folder)
        self.memory = memory
        self.disk = disk
        self.active = OrderedDict()
        self.size = 0
        self.lock = Lock()

    def set_limits(self, memory, disk):
        with self.lock:
            unchanged = (self.memory, self.disk) == (memory, disk)
            self.memory, self.disk = memory, disk
            if not unchanged:
                self.trim_memory()
                self.trim_disk()

    def get(self, key):
        with self.lock:
            if key in self.active:
                self.active.move_to_end(key)
                return self.active[key]
            path = self.folder / (key + ".png")
            if self.disk and path.is_file():
                data = path.read_bytes()
                path.touch()
                self.remember(key, data)
                return data
            return None

    def remember(self, key, data):
        if key in self.active:
            self.size -= len(self.active.pop(key))
        if len(data) <= self.memory:
            self.active[key] = data
            self.size += len(data)
        self.trim_memory()

    def trim_memory(self):
        while self.size > self.memory:
            _, previous = self.active.popitem(last=False)
            self.size -= len(previous)

    def put(self, key, data):
        with self.lock:
            self.remember(key, data)
            if not self.disk or len(data) > self.disk:
                return
            with atomic_target(self.folder / (key + ".png"), overwrite=True) as target:
                target.write_bytes(data)
            self.trim_disk()

    def trim_disk(self):
        stats = []
        for file in self.folder.glob("*.png"):
            try:
                stats.append((file.stat(), file))
            except FileNotFoundError:
                pass
        used = sum(stat.st_size for stat, _ in stats)
        for stat, file in sorted(stats, key=lambda item: item[0].st_mtime_ns):
            if used <= self.disk:
                break
            file.unlink(missing_ok=True)
            used -= stat.st_size

    def clear(self):
        with self.lock:
            self.active.clear()
            self.size = 0
            for item in self.folder.glob("*.png"):
                item.unlink(missing_ok=True)



def preview_key(project, page, index, total, dpi):
    assets = {image.asset for image in page.elements if image.asset} | {
        page.background_asset
    }
    source_state = []
    for asset in project.assets:
        if asset.id not in assets:
            continue
        path = Path(asset.path)
        try:
            stat = path.stat()
            stamp = [stat.st_size, stat.st_mtime_ns]
        except FileNotFoundError:
            stamp = None
        source_state.append((asdict(asset), stamp))
    contents = json.dumps(
        [2, asdict(page), source_state, index, total, dpi],
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(contents.encode()).hexdigest()
