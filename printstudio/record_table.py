"""Virtual, copy-on-edit view of variable data with source types preserved."""

from PySide6.QtCore import QAbstractTableModel, Qt


class RecordTable(QAbstractTableModel):
    def __init__(self, records, parent=None):
        super().__init__(parent)
        self.records = records
        self.columns = list(dict.fromkeys(key for record in records for key in record))
        self.names = self.columns.copy()
        self.edits = {}

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.records)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.columns)

    def value(self, row, col):
        return self.edits.get((row, col), self.records[row].get(self.columns[col]))

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if index.isValid() and role in (
            Qt.ItemDataRole.DisplayRole,
            Qt.ItemDataRole.EditRole,
        ):
            value = self.value(index.row(), index.column())
            return "" if value is None else str(value)
        return None

    def flags(self, index):
        return super().flags(index) | Qt.ItemFlag.ItemIsEditable

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
        r, c = index.row(), index.column()
        original = self.records[r].get(self.columns[c])
        if value == ("" if original is None else str(original)):
            self.edits.pop((r, c), None)
        else:
            self.edits[r, c] = value
        self.dataChanged.emit(index, index, [role, Qt.ItemDataRole.DisplayRole])
        return True

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            return (
                self.names[section]
                if orientation == Qt.Orientation.Horizontal
                else str(section + 1)
            )
        return None

    def rename(self, index, name):
        if not name or name in self.names and name != self.names[index]:
            return False
        self.names[index] = name
        self.headerDataChanged.emit(Qt.Orientation.Horizontal, index, index)
        return True

    def record(self, row):
        return {name: self.value(row, col) for col, name in enumerate(self.names)}
