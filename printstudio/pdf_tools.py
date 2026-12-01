from __future__ import annotations

from contextlib import ExitStack
from pathlib import Path

import pymupdf as pdf

from .layout import sequence
from .sources import PDF_LOCK, PasswordRequired
from .storage import atomic_target


def _source(stack, path, password):
    document = stack.enter_context(pdf.open(path))
    if not document.is_pdf:
        raise ValueError(f"Expected a PDF / 需要 PDF 文件: {Path(path).name}")
    if document.needs_pass:
        authorization = document.authenticate(password) if password else 0
        if not authorization:
            raise PasswordRequired(
                f"Correct password required / 需要正确密码: {Path(path).name}"
            )
        if not authorization & 4 and not document.permissions & pdf.PDF_PERM_PRINT:
            raise ValueError(f"Printing restricted / PDF 禁止打印: {Path(path).name}")
    return document


def blank_page(page, cutoff=245, fraction=0.0001):
    sample = page.get_pixmap(
        matrix=pdf.Matrix(0.34, 0.34), colorspace=pdf.csGRAY, alpha=False
    )
    return (
        sum(channel < cutoff for channel in sample.samples)
        <= len(sample.samples) * fraction
    )


def crop_white(page, margin=2, cutoff=245):
    from PIL import Image

    from .model import PT_PER_MM

    if page.rotation:
        page.remove_rotation()
    matrix = pdf.Matrix(0.5, 0.5)
    sample = page.get_pixmap(matrix=matrix, colorspace=pdf.csGRAY, alpha=False)
    gray = Image.frombytes("L", (sample.width, sample.height), sample.samples)
    ink = gray.point(lambda value: 255 if value < cutoff else 0)
    bounds = ink.getbbox()
    if bounds is None:
        return
    l, t, r, b = pdf.Rect(bounds) * ~matrix
    padding = margin * PT_PER_MM
    current = page.cropbox
    box = pdf.Rect(
        max(0, l - padding),
        max(0, t - padding),
        min(current.width, r + padding),
        min(current.height, b + padding),
    )
    if not box.is_empty and box.width > 4 and box.height > 4:
        page.set_cropbox(box + (current.x0, current.y0, current.x0, current.y0))


def retained_bookmarks(chosen, docs):
    anchors = {}
    for index, entry in enumerate(chosen, 1):
        if entry is not None:
            anchors.setdefault(entry, index)
    outlines = []
    for source, doc in enumerate(docs):
        levels = {}
        for level, title, page in doc.get_toc():
            if (source, page - 1) in anchors:
                parent = levels.get(level - 1, 0)
                outlines.append([parent + 1, title, anchors[source, page - 1]])
                levels[level] = parent + 1
            else:
                levels[level] = levels.get(level - 1, 0)
            for old in tuple(levels):
                if old > level:
                    del levels[old]
    return outlines


def split_groups(entries, docs, operation, chunk_size):
    if operation == "split_bookmarks":
        roots = {
            item[2] - 1 for item in docs[0].get_toc() if item[0] == 1 and item[2] >= 1
        }
        splits = [
            i
            for i, entry in enumerate(entries)
            if i and entry is not None and entry[1] in roots
        ]
        return [entries[a:b] for a, b in zip([0, *splits], [*splits, len(entries)])]
    if operation == "split":
        if chunk_size < 1:
            raise ValueError("Invalid split size / 拆分页数无效")
        return [entries[i : i + chunk_size] for i in range(0, len(entries), chunk_size)]
    return [entries]


def split_names(path, count):
    path = Path(path)
    return [path.with_stem(f"{path.stem}-{index + 1:03}") for index in range(count)]


def process(
    paths,
    destination,
    *,
    operation="merge",
    spec="all",
    password="",
    rotate=0,
    overwrite=False,
    language="eng",
    tessdata=None,
    dpi=300,
    skip_blank=False,
    chunk_size=1,
    output_password="",
    owner_password="",
    metadata=None,
    keep_bookmarks=True,
    outline=None,
    trim_mm=None,
    flatten=False,
    check=lambda: None,
    progress=lambda value: None,
):
    """Organize source PDF pages directly, preserving vector content and annotations."""
    paths = list(map(Path, paths))
    if not paths or Path(destination).resolve() in {path.resolve() for path in paths}:
        raise ValueError(
            "Select separate input and output files / 输入和输出文件应使用不同路径"
        )
    with PDF_LOCK, ExitStack() as stack:
        docs = [_source(stack, path, password) for path in paths]
        if operation == "split_bookmarks" and len(docs) != 1:
            raise ValueError(
                "Bookmark splitting accepts one PDF / 书签拆分只接收一个 PDF"
            )
        if operation == "interleave":
            ordered = [
                (i, n)
                for n in range(max(map(len, docs)))
                for i, doc in enumerate(docs)
                if n < len(doc)
            ]
        elif operation == "scans":
            if len(docs) != 2 or abs(len(docs[0]) - len(docs[1])) > 1:
                raise ValueError(
                    "Select two matching scans, fronts first / 请选择页数匹配的正反面扫描件，正面在前"
                )
            ordered = []
            for n in range(max(map(len, docs))):
                if n < len(docs[0]):
                    ordered.append((0, n))
                if n < len(docs[1]):
                    ordered.append((1, len(docs[1]) - n - 1))
        elif operation in {"merge", "split", "split_bookmarks", "compress", "ocr"}:
            ordered = [(i, n) for i, doc in enumerate(docs) for n in range(len(doc))]
        else:
            raise ValueError(f"Unknown PDF operation / 未知 PDF 操作: {operation}")
        entries = [
            ordered[index] if index is not None else None
            for index in sequence(spec, len(ordered))
        ]
        if skip_blank:
            selected = []
            for entry in entries:
                check()
                if entry is not None and not blank_page(docs[entry[0]][entry[1]]):
                    selected.append(entry)
            entries = selected
        if not entries:
            raise ValueError("No pages remain / 没有可输出的页面")

        def write(chosen, path):
            with atomic_target(path, overwrite) as staged, pdf.open() as out:
                index = 0
                while index < len(chosen):
                    check()
                    entry = chosen[index]
                    if entry is None:
                        out.new_page()
                        index += 1
                    else:
                        source, page_no = entry
                        original = docs[source][page_no]
                        if operation == "ocr" and not original.get_text().strip():
                            recognition = original.get_pixmap(
                                dpi=dpi, alpha=False
                            ).pdfocr_tobytes(language=language, tessdata=tessdata)
                            with pdf.open("pdf", recognition) as ocr:
                                # Keep source content and add an invisible OCR layer at the original size.
                                out.insert_pdf(
                                    docs[source], from_page=page_no, to_page=page_no
                                )
                                target = out[-1]
                                if target.rotation:
                                    target.remove_rotation()
                                sx, sy = (
                                    target.rect.width / ocr[0].rect.width,
                                    target.rect.height / ocr[0].rect.height,
                                )
                                for block in ocr[0].get_text("dict")["blocks"]:
                                    for line in block.get("lines", []):
                                        for span in line["spans"]:
                                            x, y = span["origin"]
                                            target.insert_text(
                                                (x * sx, y * sy),
                                                span["text"],
                                                fontname="china-s",
                                                fontsize=span["size"] * sy,
                                                render_mode=3,
                                            )
                            index += 1
                        else:
                            end = index + 1
                            while (
                                end < len(chosen)
                                and chosen[end] == (source, page_no + end - index)
                                and operation != "ocr"
                            ):
                                end += 1
                            out.insert_pdf(
                                docs[source],
                                from_page=page_no,
                                to_page=page_no + end - index - 1,
                            )
                            index = end
                    progress(index * 90 // len(chosen))
                if flatten:
                    out.bake(annots=True, widgets=True)
                if trim_mm is not None or rotate:
                    for page in out:
                        check()
                        if trim_mm is not None:
                            crop_white(page, trim_mm)
                        if rotate:
                            page.set_rotation((page.rotation + rotate) % 360)
                if outline is not None:
                    out.set_toc(outline)
                elif keep_bookmarks and (retained := retained_bookmarks(chosen, docs)):
                    out.set_toc(retained)
                standard = {
                    "title",
                    "author",
                    "subject",
                    "keywords",
                    "creator",
                    "producer",
                    "creationDate",
                    "modDate",
                }
                tags = {
                    key: value
                    for key, value in docs[0].metadata.items()
                    if key in standard and value
                }
                tags.update(
                    {
                        key: str(value)
                        for key, value in (metadata or {}).items()
                        if key in standard
                    }
                )
                if tags:
                    out.set_metadata(tags)
                if operation == "compress":
                    out.subset_fonts()
                encryption = {}
                if output_password or owner_password:
                    encryption.update(
                        encryption=pdf.PDF_ENCRYPT_AES_256,
                        user_pw=output_password,
                        owner_pw=owner_password or output_password,
                        permissions=pdf.PDF_PERM_PRINT | pdf.PDF_PERM_PRINT_HQ,
                    )
                out.save(
                    staged,
                    garbage=4 if operation == "compress" else 3,
                    deflate=True,
                    deflate_images=True,
                    deflate_fonts=True,
                    use_objstms=1,
                    **encryption,
                )
                check()

        groups = split_groups(entries, docs, operation, chunk_size)
        targets = (
            split_names(destination, len(groups))
            if operation.startswith("split")
            else [Path(destination)]
        )
        if {path.resolve() for path in targets} & {path.resolve() for path in paths}:
            raise ValueError(
                "Split files would replace a source / 拆分输出将覆盖原始文件"
            )
        if not overwrite and any(path.exists() for path in targets):
            raise FileExistsError("Output already exists / 已有同名的输出文件")
        for number, (entries, path) in enumerate(zip(groups, targets), 1):
            write(entries, path)
            progress(number * 100 // len(targets))
        progress(100)
    return targets


def extract_contents(
    source,
    destination,
    *,
    password="",
    text=True,
    images=True,
    attachments=True,
    spec="all",
    overwrite=False,
    check=lambda: None,
    progress=lambda _: None,
):
    from zipfile import ZIP_DEFLATED, ZipFile

    from .exports import filename

    if Path(source).resolve() == Path(destination).resolve():
        raise ValueError("Destination must differ from source / 输出路径不能覆盖源 PDF")
    if not any((text, images, attachments)):
        raise ValueError("Choose at least one content type / 请选择要提取的内容")
    with PDF_LOCK, ExitStack() as stack:
        doc = _source(stack, source, password)
        selected = sequence(spec, len(doc))
        if None in selected:
            raise ValueError("Select existing PDF pages / 请选择实际 PDF 页码")
        with (
            atomic_target(destination, overwrite) as staged,
            ZipFile(staged, "w", ZIP_DEFLATED) as archive,
        ):
            visited = set()
            for done, index in enumerate(dict.fromkeys(selected), 1):
                check()
                page = doc[index]
                if text:
                    archive.writestr(
                        f"text/{index + 1:04d}.txt",
                        page.get_text(
                            flags=pdf.TEXTFLAGS_TEXT & ~pdf.TEXT_PRESERVE_LIGATURES
                        ),
                    )
                if images:
                    for xref, alpha, *_ in page.get_images(full=True):
                        check()
                        if xref in visited:
                            continue
                        picture = doc.extract_image(xref)
                        if picture:
                            extension = picture["ext"]
                            archive.writestr(
                                f"images/{index + 1:04d}-{xref}.{extension}",
                                picture["image"],
                            )
                            if alpha:
                                mask = doc.extract_image(alpha)
                                if mask:
                                    archive.writestr(
                                        f"images/{index + 1:04d}-{xref}-alpha.{mask['ext']}",
                                        mask["image"],
                                    )
                        visited.add(xref)
                progress(done * 90 // len(selected))
            if attachments:
                for index, name in enumerate(doc.embfile_names(), 1):
                    check()
                    basename = (
                        filename("{name}", {"name": name})
                        if name.strip(" .")
                        else f"attachment-{index}"
                    )
                    archive.writestr(
                        f"attachments/{index:03d}-{basename}", doc.embfile_get(name)
                    )
        check()
    progress(100)


def read_bookmarks(path, password=""):
    with PDF_LOCK, ExitStack() as stack:
        return _source(stack, path, password).get_toc()
