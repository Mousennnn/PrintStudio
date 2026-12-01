from threading import Event

from PySide6.QtCore import QObject, QRunnable, Signal


class Cancelled(Exception):
    pass


class JobSignals(QObject):
    done = Signal(object)
    failed = Signal(object)
    progress = Signal(int)
    finished = Signal()


class Job(QRunnable):
    def __init__(self, operation):
        super().__init__()
        self.operation = operation
        self.cancelled = Event()
        self.events = JobSignals()

    def check(self):
        if self.cancelled.is_set():
            raise Cancelled()

    def run(self):
        try:
            self.check()
            result = self.operation(self.check, self.events.progress.emit)
            self.check()
        except Exception as error:  # noqa: BLE001 - worker boundary reports exceptions to the UI
            self.events.failed.emit(error)
        else:
            self.events.done.emit(result)
        finally:
            self.events.finished.emit()
