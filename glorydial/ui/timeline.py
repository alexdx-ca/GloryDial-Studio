"""Frame strip for the currently selected block: import, replace,
duplicate, delete, reorder, export frames."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QImage, QKeySequence, QPixmap, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..model.block import Block


def _pil_to_icon(image, max_size: int = 64) -> QPixmap:
    image = image.convert("RGBA")
    image.thumbnail((max_size, max_size))
    data = image.tobytes("raw", "RGBA")
    qimg = QImage(data, image.width, image.height, QImage.Format.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())


class TimelinePanel(QWidget):
    frame_selected = pyqtSignal(int)
    import_requested = pyqtSignal(str)  # file path -> append as new frame
    replace_requested = pyqtSignal(int, str)  # index, file path
    duplicate_requested = pyqtSignal(int)
    delete_requested = pyqtSignal(int)
    move_requested = pyqtSignal(int, int)  # src, dst
    export_requested = pyqtSignal(int, str)
    frame_text_changed = pyqtSignal(int, str)  # index, new text

    def __init__(self, parent=None):
        super().__init__(parent)
        self._block: Optional[Block] = None
        self.setAcceptDrops(True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        self.list = QListWidget()
        self.list.setViewMode(QListWidget.ViewMode.IconMode)
        self.list.setIconSize(QSize(64, 64))
        self.list.setFixedHeight(100)
        self.list.setFlow(QListWidget.Flow.LeftToRight)
        self.list.setMovement(QListWidget.Movement.Snap)
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.itemSelectionChanged.connect(self._on_selection_changed)
        self.list.model().rowsMoved.connect(self._on_rows_moved)
        self._delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.list)
        self._delete_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._delete_shortcut.activated.connect(self._on_delete)
        layout.addWidget(self.list, 1)

        btns = QHBoxLayout()
        self.import_btn = self._make_button("Import...", "Import image as a new frame", self._on_import)
        self.replace_btn = self._make_button("Replace...", "Replace selected frame with an image", self._on_replace)
        self.duplicate_btn = self._make_button("Duplicate", "Duplicate selected frame", self._on_duplicate)
        self.delete_btn = self._make_button("Delete", "Delete selected frame (Delete)", self._on_delete)
        self.export_btn = self._make_button("Export...", "Export selected frame as PNG", self._on_export)
        for b in (self.import_btn, self.replace_btn, self.duplicate_btn, self.delete_btn, self.export_btn):
            btns.addWidget(b)
        layout.addLayout(btns)
        self._update_buttons()

    def _make_button(self, label: str, tooltip: str, handler) -> QPushButton:
        b = QPushButton(label)
        b.setToolTip(tooltip)
        b.clicked.connect(handler)
        return b

    def _update_buttons(self) -> None:
        has_block = self._block is not None
        has_frame = has_block and self._current_index() is not None
        self.import_btn.setEnabled(has_block)
        self.replace_btn.setEnabled(has_frame)
        self.duplicate_btn.setEnabled(has_frame)
        self.delete_btn.setEnabled(has_frame)
        self.export_btn.setEnabled(has_frame)

    def show_block(self, block: Optional[Block]) -> None:
        self._block = block
        self.list.clear()
        if block is None:
            self.list.setFixedHeight(100)
            self._update_buttons()
            return
        use_text = block.text_config is not None and block.text_config.enabled
        if use_text:
            self.list.setFixedHeight(128)
            texts = block.text_config.frame_texts
            for i, frame in enumerate(block.frames):
                item = QListWidgetItem()
                item.setSizeHint(QSize(84, 112))
                self.list.addItem(item)

                cell = QWidget()
                cell_layout = QVBoxLayout(cell)
                cell_layout.setContentsMargins(2, 2, 2, 2)
                cell_layout.setSpacing(2)

                thumb = QLabel()
                thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
                thumb.setFixedSize(68, 68)
                thumb.setPixmap(_pil_to_icon(frame.image))
                cell_layout.addWidget(thumb, alignment=Qt.AlignmentFlag.AlignHCenter)

                text_val = texts[i] if i < len(texts) else ""
                edit = QLineEdit(text_val)
                edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
                edit.setFixedWidth(74)
                edit.setToolTip(f"Text for frame {i}")
                edit.editingFinished.connect(
                    lambda idx=i, e=edit: self.frame_text_changed.emit(idx, e.text())
                )
                cell_layout.addWidget(edit, alignment=Qt.AlignmentFlag.AlignHCenter)

                self.list.setItemWidget(item, cell)
        else:
            self.list.setFixedHeight(100)
            for i, frame in enumerate(block.frames):
                item = QListWidgetItem(QIcon(_pil_to_icon(frame.image)), str(i))
                self.list.addItem(item)
        self._update_buttons()

    def _current_index(self) -> Optional[int]:
        items = self.list.selectedItems()
        if not items:
            return None
        return self.list.row(items[0])

    def _on_selection_changed(self) -> None:
        self._update_buttons()
        idx = self._current_index()
        if idx is not None:
            self.frame_selected.emit(idx)

    def _on_rows_moved(self, parent, start, end, dest, row) -> None:
        dst = row if row < start else row - 1
        self.move_requested.emit(start, dst)

    def _on_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import frame image", "", "Images (*.png *.bmp *.jpg *.jpeg *.gif)")
        if path:
            self.import_requested.emit(path)

    def _on_replace(self) -> None:
        idx = self._current_index()
        if idx is None:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Replace frame image", "", "Images (*.png *.bmp *.jpg *.jpeg *.gif)")
        if path:
            self.replace_requested.emit(idx, path)

    def _on_duplicate(self) -> None:
        idx = self._current_index()
        if idx is not None:
            self.duplicate_requested.emit(idx)

    def _on_delete(self) -> None:
        idx = self._current_index()
        if idx is not None:
            self.delete_requested.emit(idx)

    def _on_export(self) -> None:
        idx = self._current_index()
        if idx is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export frame image", f"frame_{idx}.png", "PNG (*.png)")
        if path:
            self.export_requested.emit(idx, path)

    def _dropped_image_paths(self, event) -> list[str]:
        exts = {".png", ".bmp", ".jpg", ".jpeg", ".gif"}
        paths = []
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    local = url.toLocalFile()
                    if any(local.lower().endswith(ext) for ext in exts):
                        paths.append(local)
        return paths

    def dragEnterEvent(self, event) -> None:
        if self._dropped_image_paths(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        paths = self._dropped_image_paths(event)
        if not paths:
            event.ignore()
            return
        for path in paths:
            self.import_requested.emit(path)
        event.acceptProposedAction()
