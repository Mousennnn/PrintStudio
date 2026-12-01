"""Exercise the same adapters used by the desktop workbench with disposable input."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def write_docx(path):
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "[Content_Types].xml",
            """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>""",
        )
        archive.writestr(
            "_rels/.rels",
            """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>""",
        )
        archive.writestr(
            "word/document.xml",
            """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:body><w:p><w:r><w:t>Print Studio</w:t></w:r></w:p></w:body></w:document>""",
        )


def function_checks(check=lambda: None, progress=lambda _: None):
    rows = []
    with TemporaryDirectory(prefix="printstudio-diagnostics-") as directory:
        folder = Path(directory)

        def probe(name, operation, advice):
            check()
            status, detail = "passed", ""
            try:
                detail = operation() or ""
            except Exception as error:
                status, detail = "call_failed", str(error)
            rows.append(
                {"name": name, "status": status, "detail": detail, "advice": advice}
            )
            progress(45 + len(rows) * 5)

        def source(path, kind):
            from .sources import inspect

            assets = inspect(path, folder / "assets")
            if (
                not assets
                or assets[0].kind != kind
                or min(assets[0].width, assets[0].height) <= 0
            ):
                raise ValueError(
                    "The adapter returned no usable page / 导入未生成有效页面"
                )
            return f"{len(assets)} × {kind}"

        def image():
            from PIL import Image

            path = folder / "sample.png"
            Image.new("RGB", (24, 30), "white").save(path)
            return source(path, "image")

        def svg():
            path = folder / "sample.svg"
            path.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="30"><path d="M0 0 L12 20 L24 0 Z" fill="black"/></svg>',
                encoding="utf-8",
            )
            return source(path, "svg")

        def pdf():
            import pymupdf

            path = folder / "sample.pdf"
            with pymupdf.open() as document:
                document.new_page().insert_text((50, 50), "Print Studio")
                document.save(path)
            return source(path, "pdf")

        def editable_docx():
            from .editable_documents import document_pages, read_document

            path = folder / "sample.docx"
            write_docx(path)
            document = read_document(path)
            if not document.blocks or not document_pages(document, path.stem):
                raise ValueError("No editable content / 没有可编辑正文")
            return "DOCX"

        def office_docx():
            from .environment import child
            from .sources import office_engine

            path = folder / "sample.docx"
            write_docx(path)
            if not office_engine() and sys.platform != "win32":
                raise ValueError("LibreOffice is unavailable / 未检测到 LibreOffice")
            command = [sys.executable]
            if not getattr(sys, "frozen", False):
                # Use the current interpreter but bootstrap the same source or installed package.
                command.extend(("-B", "-m", "printstudio"))
            result = child(
                [*command, "_office-probe", str(path), str(folder)],
                55,
                cwd=str(Path(__file__).resolve().parent.parent),
            )
            if result.returncode:
                raise RuntimeError(
                    result.stdout.strip()
                    or f"Office process exited {result.returncode}"
                )
            return result.stdout.strip()

        def font():
            import pymupdf

            glyphs = pymupdf.Font("china-s")
            if not glyphs.has_glyph(ord("字")):
                raise ValueError("CJK glyph unavailable / 中日韩字体缺少测试字形")
            return glyphs.name

        def vector():
            from .vector_paths import svg_transform

            if svg_transform("translate(5 7)") != (1, 0, 0, 1, 5, 7):
                raise ValueError("Unexpected SVG transform / SVG 变换结果无效")
            return "SVG translate(5, 7)"

        def output():
            import pymupdf

            from .model import Project
            from .render import export_pdf

            path = folder / "output.pdf"
            export_pdf(Project(), path, [0], 72)
            with pymupdf.open(path) as document:
                if len(document) != 1:
                    raise ValueError(
                        "Output PDF has incorrect page count / 导出页数错误"
                    )
            return "PDF"

        def print_backend():
            from PySide6.QtPrintSupport import QPrinter

            from .printing import printers, submit_pdf

            names = [device.printerName() for device in printers()]
            printer = QPrinter()
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            target = folder / "spool.pdf"
            printer.setOutputFileName(str(target))
            submit_pdf(folder / "sample.pdf", printer)
            if not target.is_file() or not target.stat().st_size:
                raise ValueError("Qt produced no print output / Qt 未生成打印输出")
            return "Qt PDF · " + (", ".join(names) or "No system queues / 无系统队列")

        for name, operation, advice in (
            (
                ("图片导入", "Image import"),
                image,
                ("检查 Pillow 和图片解码能力", "Check Pillow and image decoders"),
            ),
            (
                ("SVG 导入", "SVG import"),
                svg,
                ("检查 Qt SVG 和 PyMuPDF", "Check Qt SVG and PyMuPDF"),
            ),
            (("PDF 读取", "PDF reading"), pdf, ("检查 PyMuPDF", "Check PyMuPDF")),
            (
                ("可编辑 DOCX", "Editable DOCX"),
                editable_docx,
                ("检查本地 DOCX 解析", "Check the local DOCX reader"),
            ),
            (
                ("固定版式 DOCX", "Fixed-layout DOCX"),
                office_docx,
                (
                    "检查 LibreOffice 或 Windows Office COM",
                    "Check LibreOffice or Windows Office COM",
                ),
            ),
            (
                ("中日韩字体识别", "CJK font glyph"),
                font,
                ("检查 PyMuPDF 字体", "Check PyMuPDF fonts"),
            ),
            (
                ("矢量路径变换", "Vector transform"),
                vector,
                ("检查 SVG 解析器", "Check the SVG parser"),
            ),
            (
                ("PDF 导出", "PDF export"),
                output,
                ("检查 PDF 渲染依赖", "Check PDF rendering dependencies"),
            ),
            (
                ("Qt 打印后端", "Qt print backend"),
                print_backend,
                (
                    "检查 Qt Print Support 和系统队列",
                    "Check Qt Print Support and system queues",
                ),
            ),
        ):
            probe(name, operation, advice)
    return rows


def office_probe(source, folder):
    from .sources import inspect, office_pdf

    assets = inspect(office_pdf(source, folder), folder / "assets")
    if not assets or assets[0].kind != "pdf":
        raise ValueError("Office returned no usable PDF / Office 未生成有效的 PDF")
    print(f"{len(assets)} PDF page(s)")
    return 0
