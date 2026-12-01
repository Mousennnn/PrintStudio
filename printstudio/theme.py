from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ICONS = {
    "logo": '<rect x="4" y="5" width="12" height="14" rx="2"/><path d="M8 2h10a2 2 0 0 1 2 2v11M7.5 10h5M7.5 14h5"/>',
    "edit": '<path d="m3 3 7 18 3-8 8-3L3 3z"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m4 17 5-5 4 3 3-4 5 6"/>',
    "book": '<path d="M12 5c3-2 6-2 9-1v15c-3-1-6-1-9 1-3-2-6-2-9-1V4c3-1 6-1 9 1v15"/>',
    "poster": '<path d="M9 3H4v5m11-5h5v5M4 16v5h5m11-5v5h-5M8 12h8m-4-4v8"/>',
    "photo": '<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="9" r="2.5"/><path d="M7 17v-1c0-2 2-3 5-3s5 1 5 3v1"/>',
    "tag": '<path d="M3 4h8l10 10-7 7L3 10z"/><circle cx="7.5" cy="8" r="1"/>',
    "paper": '<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7m-7 4h7"/>',
    "adjust": '<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="2.5" fill="currentColor"/><circle cx="15" cy="17" r="2.5" fill="currentColor"/>',
    "pack": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 10h18M10 10v11M16 10v11"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "open": '<path d="M3 7V5h7l2 2h8v4M3 7v13h16l3-10H6l-3 10"/>',
    "save": '<path d="M4 3h13l3 3v15H4zM8 3v6h8V3m-8 18v-7h8v7"/>',
    "undo": '<path d="m8 5-5 5 5 5M3 10h12a5 5 0 0 1 0 10"/>',
    "redo": '<path d="m16 5 5 5-5 5m5-5H9a5 5 0 0 0 0 10"/>',
    "print": '<path d="M7 8V3h10v5m-10 9H3V8h18v9h-4M7 14h10v7H7zM17 11h1"/>',
    "export": '<path d="M12 15V3m-4 4 4-4 4 4M4 13v8h16v-8"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5 9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/>',
    "left": '<path d="m15 5-7 7 7 7"/>',
    "right": '<path d="m9 5 7 7-7 7"/>',
    "tiles": '<rect x="3" y="3" width="8" height="18" rx="1"/><rect x="14" y="3" width="7" height="8" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
}


def icon(name, color="#52627b"):
    paths = ICONS[name]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" color="{color}">{paths}</svg>'
    renderer = QSvgRenderer(QByteArray(svg.encode()))
    pixmap = QPixmap(38, 38)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(2)
    return QIcon(pixmap)


def stylesheet(dark, accent_name="blue", base_size=13, scale=1, density="standard"):
    bg, panel, canvas, text, muted, border, hover, accent, tint, control = (
        (
            "#1d222b",
            "#222832",
            "#262b35",
            "#e5eaf4",
            "#a4afc1",
            "#383f4e",
            "#323a49",
            "#7296ff",
            "#303e61",
            "#272e39",
        )
        if dark
        else (
            "#f7f9fc",
            "#ffffff",
            "#e9edf4",
            "#16233c",
            "#53657f",
            "#dfe5ef",
            "#eef2f9",
            "#315fdc",
            "#eaf0ff",
            "#f8faff",
        )
    )
    accents = {
        "blue": ("#315fdc", "#244fc3", "#7296ff", "#303e61", "#eaf0ff"),
        "teal": ("#14736c", "#105c56", "#75ccc1", "#254a49", "#e2f3ef"),
        "violet": ("#7045b4", "#5a3694", "#be9cf0", "#48365e", "#f0e9fc"),
    }
    primary, pressed, bright, dark_tint, light_tint = accents[accent_name]
    accent, tint = (bright, dark_tint) if dark else (primary, light_tint)
    padding = {"compact": 4, "standard": 6, "comfortable": 9}[density]
    return f"""
    QWidget {{ color:{text}; font-size:{round((base_size + 0) * scale)}px; }}
    QMainWindow, QDialog {{ background:{bg}; }}
    QWidget#header, QWidget#stagebar, QWidget#bottom, QWidget#side, QWidget#inspector, QWidget#inspectContent {{ background:{panel}; }}
    QWidget#header, QWidget#stagebar {{ border-bottom:1px solid {border}; }}
    QWidget#bottom {{ border-top:1px solid {border}; }}
    QWidget#canvas {{ background:{canvas}; }}
    QLabel#brand {{ font-size:{round((base_size + 6) * scale)}px; font-weight:700; }}
    QLabel#section {{ color:{muted}; font-size:{round((base_size + -2) * scale)}px; font-weight:700; }}
    QLabel#title {{ font-size:{round((base_size + 5) * scale)}px; font-weight:700; }}
    QLabel#quiet {{ color:{muted}; }}
    QLabel#heroTitle {{ font-size:{round((base_size + 13) * scale)}px; font-weight:700; color:#1e3154; }}
    QLabel#heroBody {{ color:#526581; }}
    QWidget#hero {{ background:#ffffff; border:1px solid #e1e8f5; border-radius:15px; }}
    QMenuBar {{ background:{panel}; padding:3px 12px; border-bottom:1px solid {border}; }}
    QMenuBar::item {{ padding:4px 9px; border-radius:4px; }}
    QMenu, QComboBox QAbstractItemView {{ background:{panel}; border:1px solid {border}; padding:5px; }}
    QMenu::item {{ padding:6px 20px; border-radius:4px; }}
    QMenu::item:selected, QMenuBar::item:selected {{ background:{tint}; color:{accent}; }}
    QPushButton, QToolButton {{ background:{panel}; border:1px solid {border}; border-radius:7px; padding:{round(padding * scale)}px {round(10 * scale)}px; }}
    QPushButton:hover, QToolButton:hover {{ background:{hover}; }}
    QPushButton:pressed, QToolButton:pressed {{ background:{tint}; }}
    QPushButton#primary {{ background:{primary}; color:white; border-color:{primary}; font-weight:700; padding:8px 14px; }}
    QPushButton#primary:hover {{ background:{pressed}; }}
    QPushButton:disabled, QToolButton:disabled {{ color:{muted}; }}
    QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit {{
        background:{control}; border:1px solid {border}; border-radius:6px; padding:5px 7px; selection-background-color:{accent};
    }}
    QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus {{ border-color:{accent}; }}
    QListWidget, QScrollArea {{ background:{panel}; border:0; outline:0; }}
    QListWidget::item {{ border-radius:7px; min-height:{round((19 + 2 * padding) * scale)}px; padding:2px 6px; }}
    QListWidget::item:hover {{ background:{hover}; }}
    QListWidget::item:selected {{ background:{tint}; color:{accent}; }}
    QListWidget#nav::item {{ min-height:28px; }}
    QWidget#settingsPage, QListWidget#settingsNav {{ background:{panel}; }}
    QTableWidget {{ background:{panel}; gridline-color:{border}; border:1px solid {border}; }}
    QHeaderView::section {{ background:{control}; padding:5px; border:0; border-bottom:1px solid {border}; }}
    QTableWidget::item:selected {{ background:{tint}; color:{accent}; }}
    QKeySequenceEdit QLineEdit {{ min-width:100px; }}
    QTabWidget::pane {{ border:0; }}
    QTabBar::tab {{ border-bottom:2px solid {border}; color:{muted}; padding:7px 9px; }}
    QTabBar::tab:selected {{ border-bottom-color:{accent}; color:{accent}; font-weight:700; }}
    QScrollBar:vertical {{ background:{panel}; border:0; width:10px; margin:2px; }}
    QScrollBar:horizontal {{ background:{panel}; border:0; height:10px; margin:2px; }}
    QScrollBar::handle {{ background:{border}; border-radius:3px; min-height:20px; min-width:20px; }}
    QScrollBar::handle:hover {{ background:{muted}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background:transparent; }}
    QListView#pageGallery {{ background:{canvas}; border:1px solid {border}; border-radius:9px; padding:8px; outline:0; }}
    QListView#pageGallery::item {{ border:1px solid transparent; border-radius:7px; padding:6px; }}
    QListView#pageGallery::item:selected {{ background:{tint}; border-color:{accent}; color:{accent}; }}
    QListView#pageGallery::item:hover:!selected {{ background:{hover}; color:{text}; }}
    QSplitter::handle {{ background:{border}; }}
    QProgressBar {{ border:0; background:{hover}; border-radius:4px; min-height:7px; max-height:7px; }}
    QProgressBar::chunk {{ background:{accent}; border-radius:4px; }}
    QCheckBox {{ spacing:7px; }}
    """
