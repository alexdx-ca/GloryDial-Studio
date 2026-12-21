"""Layers / block tree panel."""

from __future__ import annotations

from typing import Iterable, List, Optional, Union

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QMenu,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..model.block import Project

COL_NAME, COL_ID, COL_FRAMES, COL_VISIBLE = range(4)


class LayersPanel(QWidget):
    block_selected = pyqtSignal(int)
    blocks_selected = pyqtSignal(list)  # list[int]
    visibility_toggled = pyqtSignal(int, bool)
    visibility_many_toggled = pyqtSignal(list, bool)  # list[int], visible
    delete_requested = pyqtSignal(int)
    delete_many_requested = pyqtSignal(list)  # list[int]
    duplicate_requested = pyqtSignal(int)
    add_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        self.tree = QTreeWidget()
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels(["Block", "ID", "Frames", "Visible"])
        self.tree.header().setSectionResizeMode(COL_NAME, QHeaderView.ResizeMode.Stretch)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.tree.setAlternatingRowColors(True)
        self.tree.itemSelectionChanged.connect(self._on_selection_changed)
        self.tree.itemChanged.connect(self._on_item_changed)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_context_menu)
        self._delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.tree)
        self._delete_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._delete_shortcut.activated.connect(self._on_delete_shortcut)
        self._select_all_shortcut = QShortcut(QKeySequence.StandardKey.SelectAll, self.tree)
        self._select_all_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._select_all_shortcut.activated.connect(self.tree.selectAll)
        layout.addWidget(self.tree)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("+ Add Block")
        add_btn.clicked.connect(self.add_requested.emit)
        btn_row.addWidget(add_btn)
        btn_row.addStretch(1)
        layout.addLayout(btn_row)

        self._updating = False

    def selected_type_ids(self) -> List[int]:
        ids: List[int] = []
        for item in self.tree.selectedItems():
            tid = item.data(0, Qt.ItemDataRole.UserRole)
            if tid is not None:
                ids.append(int(tid))
        return ids

    def select_blocks(self, selected_ids: Optional[Union[int, Iterable[int]]]) -> None:
        """Select the given block IDs in-place without rebuilding the tree."""
        if selected_ids is None:
            id_set = set()
        elif isinstance(selected_ids, int):
            id_set = {selected_ids}
        else:
            id_set = set(selected_ids)
        self._updating = True
        try:
            first_selected: Optional[QTreeWidgetItem] = None
            for i in range(self.tree.topLevelItemCount()):
                item = self.tree.topLevelItem(i)
                tid = item.data(0, Qt.ItemDataRole.UserRole)
                should_select = tid in id_set
                if item.isSelected() != should_select:
                    item.setSelected(should_select)
                if should_select and first_selected is None:
                    first_selected = item
            if first_selected is not None:
                self.tree.scrollToItem(first_selected)
        finally:
            self._updating = False

    def refresh(
        self,
        project: Project,
        selected_ids: Optional[Union[int, Iterable[int]]] = None,
    ) -> None:
        if selected_ids is None:
            id_set = set()
        elif isinstance(selected_ids, int):
            id_set = {selected_ids}
        else:
            id_set = set(selected_ids)
        self._updating = True
        try:
            self.tree.clear()
            for block in project.ordered_blocks_for_compile():
                item = QTreeWidgetItem([block.name, str(block.type_id), str(block.images_count), ""])
                item.setData(0, Qt.ItemDataRole.UserRole, block.type_id)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(COL_VISIBLE, Qt.CheckState.Checked if block.visible else Qt.CheckState.Unchecked)
                if block.is_hand:
                    item.setForeground(0, self.palette().highlight())
                self.tree.addTopLevelItem(item)
                if block.type_id in id_set:
                    item.setSelected(True)
        finally:
            self._updating = False

    def _on_selection_changed(self) -> None:
        if self._updating:
            return
        ids = self.selected_type_ids()
        self.blocks_selected.emit(ids)
        if len(ids) == 1:
            self.block_selected.emit(ids[0])

    def _on_item_changed(self, item: QTreeWidgetItem, column: int) -> None:
        if self._updating or column != COL_VISIBLE:
            return
        type_id = item.data(0, Qt.ItemDataRole.UserRole)
        self.visibility_toggled.emit(type_id, item.checkState(COL_VISIBLE) == Qt.CheckState.Checked)

    def _on_delete_shortcut(self) -> None:
        ids = self.selected_type_ids()
        if not ids:
            return
        if len(ids) == 1:
            self.delete_requested.emit(ids[0])
        else:
            self.delete_many_requested.emit(ids)

    def _on_context_menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        if item is None:
            return
        if not item.isSelected():
            self.tree.clearSelection()
            item.setSelected(True)
        ids = self.selected_type_ids()
        if not ids:
            return
        menu = QMenu(self)
        if len(ids) == 1:
            dup_action = menu.addAction("Duplicate frames from...")
            del_action = menu.addAction("Delete block")
            chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
            if chosen == dup_action:
                self.duplicate_requested.emit(ids[0])
            elif chosen == del_action:
                self.delete_requested.emit(ids[0])
        else:
            show_action = menu.addAction(f"Show {len(ids)} blocks")
            hide_action = menu.addAction(f"Hide {len(ids)} blocks")
            menu.addSeparator()
            del_action = menu.addAction(f"Delete {len(ids)} blocks")
            chosen = menu.exec(self.tree.viewport().mapToGlobal(pos))
            if chosen == show_action:
                self.visibility_many_toggled.emit(ids, True)
            elif chosen == hide_action:
                self.visibility_many_toggled.emit(ids, False)
            elif chosen == del_action:
                self.delete_many_requested.emit(ids)
