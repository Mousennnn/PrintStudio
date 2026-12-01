"""Specialized production operations that add ordinary editable pages."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
)

from .archive_layout import archive_pages, inventory
from .layout import booklet
from .model import Page, uid
from .render import export_pdf
from .sources import inspect
from .storage import atomic_target
from .ui_parts import column


class WorkshopViews:
    def archive_inventory(self):
        if self.task:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("分卷归档索引", "Archive volumes"))
        dialog.resize(560, 390)
        layout = column(dialog, (16, 14, 16, 14))
        listing = QListWidget()
        layout.addWidget(listing, 1)

        def choose():
            folder = QFileDialog.getExistingDirectory(
                dialog, self.trs("添加源文件夹", "Add source folder")
            )
            if folder and folder not in [
                listing.item(row).text() for row in range(listing.count())
            ]:
                listing.addItem(folder)

        layout.addWidget(self.button(self.trs("添加文件夹…", "Add folder…"), choose))
        form = self.form(layout)
        title = QLineEdit("Archive")
        capacity = self.number(4700, 1, 1000000, 0, "MB")
        checksum = QCheckBox(self.trs("计算 SHA-256", "Calculate SHA-256"))
        checksum.setChecked(True)
        form.addRow(self.trs("卷名", "Volume prefix"), title)
        form.addRow(
            self.trs("每卷容量（十进制）", "Volume capacity (decimal)"), capacity
        )
        form.addRow(checksum)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec() or not listing.count():
            return
        options = (
            [listing.item(row).text() for row in range(listing.count())],
            capacity.value() * 1_000_000,
        )
        with_hash = checksum.isChecked()
        name = title.text().strip() or "Archive"
        sheet = copy.deepcopy(self.page)

        def work(check, progress):
            manifest = inventory(
                *options, checksums=with_hash, check=check, progress=progress
            )
            return archive_pages(manifest, sheet, name)

        def applied(project):
            self.mark()
            self.project.settings["archive_manifest"] = project.settings[
                "archive_manifest"
            ]
            self.index = len(self.project.pages)
            self.project.pages.extend(project.pages)
            self.selected = []
            self.go(0 if not self.project.pages else self.index)
            self.refresh(reset=True)
            self.message(
                self.trs(
                    "已添加分卷索引，可从工具菜单保存清单",
                    "Volume indexes added. Save the manifest from Tools.",
                )
            )

        self.run_job(
            work,
            applied,
            self.trs("正在扫描目录和计算校验值…", "Scanning folders and checksums…"),
        )

    def save_archive_manifest(self):
        records = self.project.settings.get("archive_manifest")
        if not records:
            self.message(
                self.trs("此项目没有归档清单", "This project has no archive manifest")
            )
            return
        path = self.output_path("Archive check", ["JSON (*.json)"])
        if not path:
            return
        overwrite = path.exists()
        if overwrite and not self.confirm(
            self.trs("替换已有清单？", "Replace existing manifest?")
        ):
            return
        try:
            with atomic_target(path, overwrite) as staged:
                staged.write_text(
                    json.dumps(
                        {"format": 1, "volumes": records}, ensure_ascii=False, indent=2
                    ),
                    encoding="utf-8",
                )
        except OSError as error:
            self.error(error)
        else:
            self.message(str(path))

    def impose_current_book(self):
        if self.task or not self.project.pages:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(
            self.trs("将项目转为骑马钉", "Impose current project as a booklet")
        )
        layout = column(dialog, (16, 14, 16, 14))
        form = self.form(layout)
        width = self.number(297, 60, 4000, 2, "mm")
        height = self.number(210, 60, 4000, 2, "mm")
        signature = self.number(0, 0, 4000, 0)
        gutter = self.number(3, 0, 60, 2, "mm")
        binding = self.combo(
            [
                ("left", self.trs("左侧", "Left")),
                ("right", self.trs("右侧", "Right")),
                ("top", self.trs("顶部", "Top")),
            ],
            "left",
        )
        for zh, en, field in (
            ("纸张宽", "Sheet width", width),
            ("纸张高", "Sheet height", height),
            ("分帖页数（0 为整本）", "Signature pages (0 for entire book)", signature),
            ("装订留白", "Gutter", gutter),
            ("装订边", "Binding edge", binding),
        ):
            form.addRow(self.trs(zh, en), field)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        sheet = Page(width.value(), height.value(), (5, 5, 5, 5))
        options = {
            "signature": signature.value(),
            "binding": binding.currentData(),
            "gutter": gutter.value(),
        }
        project = copy.deepcopy(self.project)
        source = self.cache / f"book-{uid()}.pdf"

        def work(check, progress):
            export_pdf(
                project, source, check=check, progress=progress, page_boxes=False
            )
            sources = inspect(source, self.cache, check=check)
            try:
                pages = booklet(sources, sheet, **options)
            except ValueError:
                source.unlink(missing_ok=True)
                raise
            return pages, sources

        def applied(result):
            pages, sources = result
            self.mark()
            self.project.assets.extend(sources)
            self.index = len(self.project.pages)
            self.project.pages.extend(pages)
            self.selected = []
            self.refresh(assets=True, reset=True)
            self.message(
                self.trs(
                    "骑马钉页已追加，原阅读顺序页面保留",
                    "Booklet sheets appended after the reading-order pages",
                )
            )

        self.run_job(work, applied, self.trs("正在拼版…", "Imposing booklet…"))

    def edit_bookmarks(self):
        from .pdf_tools import process, read_bookmarks

        source, _ = QFileDialog.getOpenFileName(
            self, self.trs("打开 PDF", "Open PDF"), "", "PDF (*.pdf)"
        )
        if not source:
            return
        password, ok = QInputDialog.getText(
            self,
            self.trs("PDF 打开密码", "PDF password"),
            self.trs("无密码时留空", "Leave blank for an unencrypted PDF"),
            QLineEdit.EchoMode.Password,
        )
        if not ok:
            return
        try:
            entries = read_bookmarks(source, password)
        except (OSError, ValueError, RuntimeError) as error:
            self.error(error)
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("编辑 PDF 书签", "Edit PDF bookmarks"))
        dialog.resize(640, 430)
        layout = column(dialog, (16, 14, 16, 14))
        editor = QPlainTextEdit(
            "\n".join(
                f"{level}\t{page}\t{title}"
                for level, title, page in entries
                if page >= 1
            )
        )
        editor.setPlaceholderText(
            self.trs(
                "每行：层级、页码、标题，用制表符分隔",
                "Each line: level, page, title separated by tabs",
            )
        )
        layout.addWidget(editor, 1)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        new = []
        try:
            for line in editor.toPlainText().splitlines():
                if line.strip():
                    level, page, title = line.split("\t", 2)
                    new.append([int(level), title.strip(), int(page)])
        except ValueError:
            self.error(self.trs("书签行格式无效", "Invalid bookmark row format"))
            return
        output = self.output_path(f"{Path(source).stem}-bookmarks", ["PDF (*.pdf)"])
        if not output:
            return
        overwrite = output.exists()
        if overwrite and not self.confirm(
            self.trs("替换输出 PDF？", "Replace output PDF?")
        ):
            return
        self.run_job(
            lambda check, progress: process(
                [source],
                output,
                password=password,
                outline=new,
                overwrite=overwrite,
                check=check,
                progress=progress,
            ),
            lambda _: self.message(str(output)),
            self.trs("正在写入书签…", "Writing bookmarks…"),
        )
