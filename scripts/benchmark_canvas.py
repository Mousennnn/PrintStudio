"""Measure a real Qt canvas and raster composition for deterministic paper objects."""

import json
import platform
import statistics
import time

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from printstudio.canvas import Canvas
from printstudio.model import Element, Page, Project
from printstudio.render import preview, preview_layers


def main():
    app = QApplication.instance() or QApplication([])
    view = Canvas()
    view.resize(850, 650)
    view.show()
    samples = []
    for count in (24, 100, 500, 1000):
        elements = [
            Element("rect", 10 + 4 * (i % 40), 10 + 6 * (i // 40), 3, 4, fill="#355d84")
            for i in range(count)
        ]
        page = Page(elements=elements)
        model = Project([page])
        start = time.perf_counter()
        view.load_page(page, 0, selected=[elements[0].id])
        view.set_preview(preview(model, 0, 100))
        elapsed = time.perf_counter() - start
        start = time.perf_counter()
        view.set_layers(preview_layers(model, 0, 100, 0, 1, moving=[elements[0].id]))
        proxy_ms = 1000 * (time.perf_counter() - start)
        handle = view.handles[elements[0].id]
        view.interacting = True
        timings = []
        for delta in range(20):
            start = time.perf_counter()
            handle.setPos(QPointF(10 + 0.5 * delta, 10))
            view.viewport().repaint()
            app.processEvents()
            timings.append(1000 * (time.perf_counter() - start))
        samples.append(
            {
                "elements": count,
                "compose_ms": round(elapsed * 1000, 2),
                "proxy_ms": round(proxy_ms, 2),
                "move_repaint_median_ms": round(statistics.median(timings), 2),
            }
        )
    print(
        json.dumps(
            {
                "platform": platform.platform(),
                "backend": app.platformName(),
                "samples": samples,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
