from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget


def column(parent=None, margins=(0, 0, 0, 0), spacing=8):
    layout = QVBoxLayout(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def row(parent=None, margins=(0, 0, 0, 0), spacing=8):
    layout = QHBoxLayout(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return layout


def label(value, name=""):
    control = QLabel(value)
    if name:
        control.setObjectName(name)
    return control


def widget(name):
    control = QWidget()
    control.setObjectName(name)
    return control
