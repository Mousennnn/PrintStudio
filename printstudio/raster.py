"""Bounded-memory PNG rasterization in horizontal strips."""

import struct
import zlib
from io import BytesIO

import pymupdf as pdf
from PIL import Image


def chunk(stream, kind, content):
    stream.write(struct.pack(">I", len(content)))
    stream.write(kind)
    stream.write(content)
    stream.write(struct.pack(">I", zlib.crc32(content, zlib.crc32(kind))))


def write_png(
    page, destination, dpi, alpha, check=lambda: None, *, band_bytes=8 * 1024**2
):
    matrix = pdf.Matrix(dpi / 72, dpi / 72)
    clip_inverse = ~matrix
    bounds = (page.rect * matrix).irect
    width, height = bounds.width, bounds.height
    if not 0 < width < 2**31 or not 0 < height < 2**31:
        raise ValueError("Invalid PNG dimensions / PNG 尺寸无效")
    samples = 4 if alpha else 3
    band_height = max(1, band_bytes // (samples * width))
    display = page.get_displaylist(annots=False)
    encoder = zlib.compressobj(level=5)
    with destination.open("wb") as stream:
        stream.write(b"\x89PNG\r\n\x1a\n")
        chunk(
            stream,
            b"IHDR",
            struct.pack(">IIBBBBB", width, height, 8, 6 if alpha else 2, 0, 0, 0),
        )
        per_meter = round(dpi / 0.0254)
        chunk(stream, b"pHYs", struct.pack(">IIB", per_meter, per_meter, 1))
        for y in range(bounds.y0, bounds.y1, band_height):
            check()
            end = min(y + band_height, bounds.y1)
            # Render a halo around each band so antialiasing has neighbouring pixels.
            clip = (
                pdf.Rect(bounds.x0 - 2, y - 12, bounds.x1 + 2, end + 12) * clip_inverse
            )
            pix = display.get_pixmap(
                matrix=matrix, colorspace=pdf.csRGB, clip=clip, alpha=alpha
            )
            if alpha:
                image = Image.open(BytesIO(pix.tobytes("png")))
                data = (
                    image.tobytes()
                )  # MuPDF's PNG conversion removes premultiplication.
            else:
                data = pix.samples
            stride = pix.width * samples
            for line in range(y, end):
                offset = (line - pix.y) * stride + (bounds.x0 - pix.x) * samples
                output = encoder.compress(
                    b"\x00" + data[offset : offset + samples * width]
                )
                if output:
                    chunk(stream, b"IDAT", output)
        chunk(stream, b"IDAT", encoder.flush())
        chunk(stream, b"IEND", b"")
