"""QUndoCommand implementations for GloryDial Studio."""

from __future__ import annotations

from typing import Callable, List, Optional, Tuple

from PyQt6.QtGui import QUndoCommand

from ..model.block import Block, Frame, Project


class _BaseCommand(QUndoCommand):
    def __init__(self, text: str, refresh_cb: Callable[[], None]):
        super().__init__(text)
        self._refresh_cb = refresh_cb


class MoveBlockCommand(_BaseCommand):
    _MERGE_ID = 1001

    def __init__(
        self,
        project: Project,
        type_id: int,
        old_xy: Tuple[int, int],
        new_xy: Tuple[int, int],
        refresh_cb: Callable[[], None],
    ):
        super().__init__(f"Move block {type_id}", refresh_cb)
        self._project = project
        self._type_id = type_id
        self._old_xy = old_xy
        self._new_xy = new_xy

    def id(self) -> int:
        return self._MERGE_ID

    def mergeWith(self, other: QUndoCommand) -> bool:
        if not isinstance(other, MoveBlockCommand):
            return False
        if other._type_id != self._type_id or other._project is not self._project:
            return False
        self._new_xy = other._new_xy
        return True

    def redo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            block.x, block.y = self._new_xy
        self._refresh_cb()

    def undo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            block.x, block.y = self._old_xy
        self._refresh_cb()


class SetPropertyCommand(_BaseCommand):
    def __init__(
        self,
        project: Project,
        type_id: int,
        field: str,
        old_val,
        new_val,
        refresh_cb: Callable[[], None],
    ):
        super().__init__(f"Change {field}", refresh_cb)
        self._project = project
        self._type_id = type_id
        self._field = field
        self._old_val = old_val
        self._new_val = new_val

    def redo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            setattr(block, self._field, self._new_val)
        self._refresh_cb()

    def undo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            setattr(block, self._field, self._old_val)
        self._refresh_cb()


class ToggleVisibilityCommand(_BaseCommand):
    def __init__(
        self,
        project: Project,
        type_id: int,
        old_visible: bool,
        new_visible: bool,
        refresh_cb: Callable[[], None],
    ):
        super().__init__("Toggle visibility", refresh_cb)
        self._project = project
        self._type_id = type_id
        self._old_visible = old_visible
        self._new_visible = new_visible

    def redo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            block.visible = self._new_visible
        self._refresh_cb()

    def undo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            block.visible = self._old_visible
        self._refresh_cb()


class AddBlockCommand(_BaseCommand):
    def __init__(
        self,
        project: Project,
        type_id: int,
        refresh_cb: Callable[[Optional[int]], None],
    ):
        super().__init__(f"Add block {type_id}", lambda: refresh_cb(self._type_id))
        self._project = project
        self._type_id = type_id
        self._select_cb = refresh_cb
        self._block: Optional[Block] = None

    def redo(self) -> None:
        if self._block is None:
            self._block = self._project.add_block(self._type_id)
        else:
            self._project.blocks[self._type_id] = self._block
        self._select_cb(self._type_id)

    def undo(self) -> None:
        self._project.remove_block(self._type_id)
        self._select_cb(None)


class DeleteBlockCommand(_BaseCommand):
    def __init__(
        self,
        project: Project,
        block: Block,
        refresh_cb: Callable[[Optional[int]], None],
    ):
        super().__init__(f"Delete block {block.type_id}", lambda: refresh_cb(None))
        self._project = project
        self._block = block
        self._type_id = block.type_id
        self._select_cb = refresh_cb

    def redo(self) -> None:
        self._project.remove_block(self._type_id)
        self._select_cb(None)

    def undo(self) -> None:
        self._project.blocks[self._type_id] = self._block
        self._select_cb(self._type_id)


class ReplaceFramesCommand(_BaseCommand):
    def __init__(
        self,
        project: Project,
        type_id: int,
        old_frames: List[Frame],
        new_frames: List[Frame],
        text: str,
        refresh_cb: Callable[[], None],
    ):
        super().__init__(text, refresh_cb)
        self._project = project
        self._type_id = type_id
        self._old_frames = list(old_frames)
        self._new_frames = list(new_frames)

    def redo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            block.frames = list(self._new_frames)
        self._refresh_cb()

    def undo(self) -> None:
        block = self._project.blocks.get(self._type_id)
        if block is not None:
            block.frames = list(self._old_frames)
        self._refresh_cb()
