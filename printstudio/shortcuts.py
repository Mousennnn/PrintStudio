"""Persistent Qt action bindings and shortcut conflict detection."""

from dataclasses import dataclass

from PySide6.QtGui import QKeySequence

PORTABLE = QKeySequence.SequenceFormat.PortableText


def sequence(value):
    if not isinstance(value, str):
        return QKeySequence()
    binding = QKeySequence.fromString(value, PORTABLE)
    if value and not binding.toString(PORTABLE):
        binding = QKeySequence.fromString(value, QKeySequence.SequenceFormat.NativeText)
    return binding


@dataclass
class Shortcut:
    key: str
    name: tuple
    group: tuple
    default: str
    action: object


def conflicts(bindings):
    active = [(key, sequence(value)) for key, value in bindings.items() if value]
    matches = QKeySequence.SequenceMatch.NoMatch
    for index, (key, first) in enumerate(active):
        for other, second in active[index + 1 :]:
            if first.matches(second) != matches or second.matches(first) != matches:
                return key, other
    return None


def current(settings, shortcut):
    value = settings.value(f"shortcut/{shortcut.key}", shortcut.default)
    binding = sequence(value).toString(PORTABLE)
    return binding if binding or value == "" else shortcut.default

