"""Validated application preferences layered over the existing QSettings store."""

from dataclasses import dataclass

from PySide6.QtCore import QByteArray, QLocale, QSettings

from .model import PAPERS


@dataclass(frozen=True)
class Setting:
    default: object
    choices: tuple = ()
    minimum: int = 0
    maximum: int = 0
    restart: bool = False

    @property
    def allows_empty(self):
        return self.default == ""

    def validate(self, value, *, stored=False):
        expected = type(self.default)
        if stored and isinstance(value, str):
            if expected is bool:
                value = {"true": True, "false": False, "1": True, "0": False}.get(
                    value.lower()
                )
            if expected is int:
                try:
                    value = int(value)
                except ValueError:
                    pass
        if type(value) is not expected:
            raise ValueError(value)
        if self.choices and value not in self.choices:
            raise ValueError(value)
        if expected is int and not self.minimum <= value <= self.maximum:
            raise ValueError(value)
        if expected is str and (
            "\x00" in value
            or len(value) > 4096
            or (not value and not self.allows_empty)
        ):
            raise ValueError(value)
        return value


FIELDS = {
    "language": Setting("zh", ("zh", "en", "system")),
    "theme": Setting("system", ("system", "light", "dark")),
    "appearance/accent": Setting("blue", ("blue", "teal", "violet")),
    "appearance/scale": Setting(100, minimum=80, maximum=150),
    "appearance/density": Setting("standard", ("compact", "standard", "comfortable")),
    "appearance/font": Setting(""),
    "appearance/font_size": Setting(13, minimum=10, maximum=22),
    "appearance/animations": Setting(True),
    "general/startup": Setting("blank", ("blank", "last", "example"), restart=True),
    "general/startup_tips": Setting(True, restart=True),
    "general/work_directory": Setting(""),
    "general/recent_limit": Setting(12, minimum=0, maximum=50),
    "general/window_width": Setting(1400, minimum=870, maximum=3840, restart=True),
    "general/window_height": Setting(890, minimum=580, maximum=2160, restart=True),
    "general/remember_window": Setting(True),
    "general/confirm_close": Setting(False),
    "workspace/smart_snap": Setting(True),
    "workspace/import_directory": Setting(""),
    "workspace/export_directory": Setting(""),
    "workspace/temp_directory": Setting("", restart=True),
    "workspace/autosave": Setting(True),
    "workspace/autosave_seconds": Setting(45, minimum=10, maximum=900),
    "workspace/recovery": Setting("manual", ("manual", "latest"), restart=True),
    "output/image_fit": Setting("contain", ("contain", "cover", "stretch")),
    "output/document_import": Setting("fixed", ("fixed", "editable")),
    "output/paper": Setting("A4", tuple(PAPERS)),
    "output/format": Setting(
        "PDF", ("PDF", "PNG", "JPEG", "TIFF", "WEBP", "BMP", "SVG")
    ),
    "output/dpi": Setting(0, minimum=0, maximum=2400),
    "output/quality": Setting(92, minimum=1, maximum=100),
    "output/confirm_overwrite": Setting(True),
    "printing/printer": Setting(""),
    "printing/paper": Setting("project", ("project", *PAPERS)),
    "printing/orientation": Setting("project", ("project", "portrait", "landscape")),
    "printing/color": Setting("driver", ("driver", "color", "gray")),
    "printing/dpi": Setting(0, minimum=0, maximum=2400),
    "printing/duplex": Setting("default", ("default", "single", "long", "short")),
    "printing/copies": Setting(1, minimum=1, maximum=99),
    "printing/preview": Setting(False),
    "advanced/cache_memory": Setting(24, minimum=0, maximum=256),
    "advanced/cache_disk": Setting(96, minimum=0, maximum=2048),
    "advanced/log_level": Setting("warning", ("debug", "info", "warning", "error")),
}


class SettingsManager:
    def __init__(self, backend=None):
        self.backend = backend if backend is not None else QSettings()

    def get(self, key):
        field = FIELDS[key]
        value = self.backend.value(key, field.default)
        try:
            return field.validate(value, stored=True)
        except ValueError:
            return field.default

    def save(self, changes):
        validated = {key: FIELDS[key].validate(value) for key, value in changes.items()}
        for key, value in validated.items():
            self.backend.setValue(key, value)
        self.backend.setValue("settings/schema", 1)
        self.backend.sync()
        if self.backend.status() == QSettings.Status.AccessError:
            raise OSError("Cannot write application preferences / 无法写入应用设置")

    def geometry(self, key):
        value = self.backend.value("workspace/" + key)
        return value if isinstance(value, QByteArray) and not value.isEmpty() else None

    def recent_paths(self):
        value = self.backend.value("recent", [])
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, (list, tuple)):
            return []
        return [item for item in value if isinstance(item, str) and item][
            : self.get("general/recent_limit")
        ]

    def english(self):
        language = self.get("language")
        return language == "en" or (
            language == "system"
            and QLocale.system().language() != QLocale.Language.Chinese
        )
