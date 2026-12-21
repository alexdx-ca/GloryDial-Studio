"""GloryDial Studio main window."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Optional

from PIL import Image, ImageSequence
from PyQt6.QtCore import QSettings, QTimer, Qt
from PyQt6.QtGui import QAction, QKeySequence, QUndoStack
from PyQt6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QStatusBar,
    QToolBar,
    QWidget,
)

from ..formats import reader, sidecar, writer
from ..formats.errors import ValidationError
from ..model import block_schema
from ..model.block import Block, Frame, Project, ProjectHeader, TextLayerConfig
from ..model.device import Device, DeviceDatabase
from ..rendering.simulation import SimState
from ..rendering.text_frames import folder_font_manager, render_text_frames
from .canvas import WatchCanvasView
from .dialogs.add_block_dialog import AddBlockDialog
from .dialogs.device_manager import DeviceManagerDialog
from .dialogs.new_project_dialog import NewProjectDialog
from .layers import LayersPanel
from .properties import PropertiesPanel
from .simulation_panel import SimulationPanel
from .style import DARK_QSS
from .timeline import TimelinePanel
from .undo_commands import (
    AddBlockCommand,
    DeleteBlockCommand,
    MoveBlockCommand,
    ReplaceFramesCommand,
    SetPropertyCommand,
    ToggleVisibilityCommand,
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GloryDial Studio")
        self.resize(1440, 900)

        self.device_db = DeviceDatabase()
        self.project = self._make_blank_project()
        self.current_path: Optional[str] = None
        self._last_open_dir: str = ""
        self._selected_type_id: Optional[int] = None
        self.undo_stack = QUndoStack(self)
        self.undo_stack.cleanChanged.connect(self._update_window_title)
        self._bg_anim_start: Optional[float] = None
        self._bg_anim_timer = QTimer(self)
        self._bg_anim_timer.timeout.connect(self._tick_bg_animation)
        self._anim_timers: dict[str, QTimer] = {}
        self.setAcceptDrops(True)

        self._build_ui()
        self._load_settings()
        self._refresh_folder_fonts()
        self._refresh_all()
        self._update_window_title()

    # ------------------------------------------------------------------
    def _make_blank_project(self) -> Project:
        return Project(header=ProjectHeader(), screen_width=410, screen_height=502, compression_version=3)

    def _build_ui(self) -> None:
        self.canvas = WatchCanvasView()
        self.setCentralWidget(self.canvas)
        self.canvas.block_selected.connect(self._on_canvas_selected)
        self.canvas.block_moved.connect(self._on_block_moved)

        self.layers_panel = LayersPanel()
        self.layers_panel.block_selected.connect(self._on_layers_selected)
        self.layers_panel.visibility_toggled.connect(self._on_visibility_toggled)
        self.layers_panel.delete_requested.connect(self._on_delete_block)
        self.layers_panel.duplicate_requested.connect(self._on_duplicate_frames_from)
        self.layers_panel.add_requested.connect(self._on_add_block)
        self.layers_dock = QDockWidget("Layers", self)
        self.layers_dock.setObjectName("LayersDock")
        self.layers_dock.setWidget(self._wrap_in_scroll_area(self.layers_panel))
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.layers_dock)

        self.properties_panel = PropertiesPanel()
        self.properties_panel.property_changed.connect(self._on_property_changed)
        self.properties_panel.text_config_changed.connect(self._on_text_config_changed)
        self.properties_panel.folder_fonts_refresh_requested.connect(self._refresh_folder_fonts)
        self.properties_dock = QDockWidget("Properties", self)
        self.properties_dock.setObjectName("PropertiesDock")
        self.properties_dock.setWidget(self._wrap_in_scroll_area(self.properties_panel))
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.properties_dock)

        self.simulation_panel = SimulationPanel()
        self.simulation_panel.changed.connect(self._on_sim_changed)
        self.sim_dock = QDockWidget("Simulation", self)
        self.sim_dock.setObjectName("SimulationDock")
        self.sim_dock.setWidget(self._wrap_in_scroll_area(self.simulation_panel))
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.sim_dock)

        self.timeline_panel = TimelinePanel()
        self.timeline_panel.import_requested.connect(self._on_frame_import)
        self.timeline_panel.replace_requested.connect(self._on_frame_replace)
        self.timeline_panel.duplicate_requested.connect(self._on_frame_duplicate)
        self.timeline_panel.delete_requested.connect(self._on_frame_delete)
        self.timeline_panel.move_requested.connect(self._on_frame_move)
        self.timeline_panel.export_requested.connect(self._on_frame_export)
        self.timeline_panel.frame_text_changed.connect(self._on_frame_text_changed)
        self.timeline_dock = QDockWidget("Frames", self)
        self.timeline_dock.setObjectName("FramesDock")
        self.timeline_dock.setWidget(self._wrap_in_scroll_area(self.timeline_panel))
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.timeline_dock)

        self._build_menu_and_toolbar()

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status_label = QLabel()
        self.status.addPermanentWidget(self.status_label)

    def _build_menu_and_toolbar(self) -> None:
        menu = self.menuBar()

        file_menu = menu.addMenu("&File")
        self._add_action(file_menu, "&New...", self._on_new, QKeySequence.StandardKey.New)
        self._add_action(file_menu, "&Open BIN...", self._on_open, QKeySequence.StandardKey.Open)
        self._add_action(file_menu, "&Save", self._on_save, QKeySequence.StandardKey.Save)
        self._add_action(file_menu, "Save &As...", self._on_save_as, QKeySequence.StandardKey.SaveAs)
        file_menu.addSeparator()
        self._add_action(file_menu, "Export Preview as PNG...", self._on_export_preview)
        file_menu.addSeparator()
        self._add_action(file_menu, "E&xit", self.close)

        edit_menu = menu.addMenu("&Edit")
        undo_action = self.undo_stack.createUndoAction(self, "&Undo")
        undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        edit_menu.addAction(undo_action)
        redo_action = self.undo_stack.createRedoAction(self, "&Redo")
        redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        edit_menu.addAction(redo_action)

        device_menu = menu.addMenu("&Device")
        self._add_action(device_menu, "Device &Manager...", self._on_device_manager)

        view_menu = menu.addMenu("&View")
        self._add_action(view_menu, "Zoom &In", self.canvas.zoom_in, QKeySequence.StandardKey.ZoomIn)
        self._add_action(view_menu, "Zoom &Out", self.canvas.zoom_out, QKeySequence.StandardKey.ZoomOut)
        self._add_action(view_menu, "&Actual Size (100%)", self.canvas.reset_zoom, "Ctrl+0")
        self._add_action(view_menu, "Fit Canvas", self.canvas.fit_to_view, "Ctrl+1")
        view_menu.addSeparator()
        for dock in (self.layers_dock, self.properties_dock, self.sim_dock, self.timeline_dock):
            view_menu.addAction(dock.toggleViewAction())

        help_menu = menu.addMenu("&Help")
        self._add_action(help_menu, "&About", self._on_about)

        toolbar = QToolBar("Main")
        toolbar.setObjectName("MainToolBar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        self._add_toolbar_action(toolbar, "New", "Create a new watch face project (Ctrl+N)", self._on_new, QKeySequence.StandardKey.New)
        self._add_toolbar_action(toolbar, "Open", "Open a .bin watch face file (Ctrl+O)", self._on_open, QKeySequence.StandardKey.Open)
        self._add_toolbar_action(toolbar, "Save", "Save the current watch face (Ctrl+S)", self._on_save, QKeySequence.StandardKey.Save)
        toolbar.addSeparator()
        self._add_toolbar_action(toolbar, "Add Block", "Add a new block to the watch face", self._on_add_block)
        toolbar.addSeparator()
        self._add_toolbar_action(toolbar, "Devices", "Open the Device Manager", self._on_device_manager)

    def _wrap_in_scroll_area(self, widget: QWidget) -> QScrollArea:
        scroll = QScrollArea(self)
        scroll.setWidget(widget)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        return scroll

    def _add_action(self, menu, text, handler, shortcut=None) -> QAction:
        action = QAction(text, self)
        action.triggered.connect(handler)
        if shortcut:
            action.setShortcut(shortcut)
        menu.addAction(action)
        return action

    def _add_toolbar_action(self, toolbar: QToolBar, text: str, tooltip: str, handler, shortcut=None) -> QAction:
        action = QAction(text, self)
        action.setToolTip(tooltip)
        if shortcut:
            action.setShortcut(shortcut)
        action.triggered.connect(handler)
        toolbar.addAction(action)
        return action

    def _settings(self) -> QSettings:
        return QSettings("GloryDial", "GloryDialStudio")

    def _load_settings(self) -> None:
        settings = self._settings()
        geom = settings.value("geometry")
        if geom is not None:
            self.restoreGeometry(geom)
        state = settings.value("windowState")
        if state is not None:
            self.restoreState(state)
        self._last_open_dir = str(settings.value("lastOpenDir", ""))

    def _save_settings(self) -> None:
        settings = self._settings()
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("windowState", self.saveState())
        settings.setValue("lastOpenDir", self._last_open_dir)

    # ------------------------------------------------------------------
    def _refresh_all(self, keep_selection: bool = True) -> None:
        sel = self._selected_type_id if keep_selection else None
        self.layers_panel.refresh(self.project, sel)
        self.canvas.load_project(self.project, self.simulation_panel.state)
        self.canvas.select_block(sel)
        self._show_selected_block()
        self._sync_bg_anim_timer()
        self.status_label.setText(
            f"{self.project.screen_width}x{self.project.screen_height} · "
            f"Compression V{self.project.compression_version} · "
            f"{len(self.project.blocks)} block(s)"
        )

    def _update_window_title(self, _clean: bool = True) -> None:
        name = Path(self.current_path).name if self.current_path else "Untitled"
        dirty = "*" if not self.undo_stack.isClean() else ""
        self.setWindowTitle(f"GloryDial Studio — {name}{dirty}")

    def _confirm_discard_changes(self) -> bool:
        if self.undo_stack.isClean():
            return True
        reply = QMessageBox.question(
            self,
            "Unsaved changes",
            "You have unsaved changes. Discard them and continue?",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return reply == QMessageBox.StandardButton.Discard

    def _set_selection_and_refresh(self, type_id: Optional[int]) -> None:
        self._selected_type_id = type_id
        self._refresh_all(keep_selection=type_id is not None)

    def _show_selected_block(self) -> None:
        block = self.project.blocks.get(self._selected_type_id) if self._selected_type_id else None
        self.properties_panel.show_block(block)
        self.timeline_panel.show_block(block)

    # ---- selection sync ------------------------------------------------
    def _on_canvas_selected(self, type_id) -> None:
        self._selected_type_id = type_id
        self.layers_panel.refresh(self.project, type_id)
        self._show_selected_block()
        self._sync_bg_anim_timer()

    def _on_layers_selected(self, type_id: int) -> None:
        self._selected_type_id = type_id
        self.canvas.select_block(type_id)
        self._show_selected_block()
        self._sync_bg_anim_timer()

    # ---- block editing ---------------------------------------------------
    def _on_block_moved(self, type_id: int, x: int, y: int) -> None:
        block = self.project.blocks.get(type_id)
        if block is None or (block.x, block.y) == (x, y):
            return
        self.undo_stack.push(
            MoveBlockCommand(self.project, type_id, (block.x, block.y), (x, y), self._refresh_all)
        )

    def _on_property_changed(self, type_id: int, field: str, value) -> None:
        block = self.project.blocks.get(type_id)
        if block is None:
            return
        old_val = getattr(block, field)
        if old_val == value:
            return
        self.undo_stack.push(
            SetPropertyCommand(self.project, type_id, field, old_val, value, self._refresh_all)
        )

    def _on_visibility_toggled(self, type_id: int, visible: bool) -> None:
        block = self.project.blocks.get(type_id)
        if block is None or block.visible == visible:
            return
        self.undo_stack.push(
            ToggleVisibilityCommand(self.project, type_id, block.visible, visible, self._refresh_all)
        )

    def _on_delete_block(self, type_id: int) -> None:
        block = self.project.blocks.get(type_id)
        if block is None:
            return
        self.undo_stack.push(
            DeleteBlockCommand(self.project, block, self._set_selection_and_refresh)
        )

    def _on_add_block(self) -> None:
        dlg = AddBlockDialog(self.project, self)
        if dlg.exec() and dlg.chosen_type_id is not None:
            self.undo_stack.push(
                AddBlockCommand(self.project, dlg.chosen_type_id, self._set_selection_and_refresh)
            )

    def _on_duplicate_frames_from(self, target_type_id: int) -> None:
        target = self.project.blocks.get(target_type_id)
        if target is None:
            return
        candidates = [
            b for b in self.project.blocks.values()
            if b.type_id != target_type_id and b.frames
        ]
        if not candidates:
            QMessageBox.information(self, "No source blocks", "No other blocks have frames to copy.")
            return
        labels = [f"{b.name} (ID {b.type_id}, {len(b.frames)} frame(s))" for b in candidates]
        chosen, ok = QInputDialog.getItem(
            self, "Duplicate frames from...", "Source block:", labels, 0, False
        )
        if not ok or not chosen:
            return
        src = candidates[labels.index(chosen)]
        old_frames = list(target.frames)
        new_frames = [Frame(f.image.copy()) for f in src.frames]
        self.undo_stack.push(
            ReplaceFramesCommand(
                self.project,
                target_type_id,
                old_frames,
                new_frames,
                f"Duplicate frames from {src.name}",
                self._refresh_all,
            )
        )

    # ---- frame editing ---------------------------------------------------
    def _current_block(self) -> Optional[Block]:
        return self.project.blocks.get(self._selected_type_id) if self._selected_type_id else None

    def _on_frame_import(self, path: str) -> None:
        block = self._current_block()
        if block is None:
            return
        try:
            with Image.open(path) as img:
                frames = [
                    Frame(frame.convert("RGBA").copy())
                    for frame in ImageSequence.Iterator(img)
                ]
        except Exception as e:
            QMessageBox.warning(self, "Could not open image", str(e))
            return
        old_frames = list(block.frames)
        new_frames = old_frames + frames
        self.undo_stack.push(
            ReplaceFramesCommand(self.project, block.type_id, old_frames, new_frames, "Import frame(s)", self._refresh_all)
        )

    def _on_frame_replace(self, index: int, path: str) -> None:
        block = self._current_block()
        if block is None or not (0 <= index < len(block.frames)):
            return
        try:
            image = Image.open(path).convert("RGBA")
        except Exception as e:
            QMessageBox.warning(self, "Could not open image", str(e))
            return
        old_frames = list(block.frames)
        new_frames = list(block.frames)
        new_frames[index] = Frame(image)
        self.undo_stack.push(
            ReplaceFramesCommand(self.project, block.type_id, old_frames, new_frames, "Replace frame", self._refresh_all)
        )

    def _on_frame_duplicate(self, index: int) -> None:
        block = self._current_block()
        if block is None or not (0 <= index < len(block.frames)):
            return
        old_frames = list(block.frames)
        new_frames = list(block.frames)
        new_frames.insert(index + 1, Frame(old_frames[index].image.copy()))
        self.undo_stack.push(
            ReplaceFramesCommand(self.project, block.type_id, old_frames, new_frames, "Duplicate frame", self._refresh_all)
        )

    def _on_frame_delete(self, index: int) -> None:
        block = self._current_block()
        if block is None or not (0 <= index < len(block.frames)):
            return
        old_frames = list(block.frames)
        new_frames = list(block.frames)
        del new_frames[index]
        self.undo_stack.push(
            ReplaceFramesCommand(self.project, block.type_id, old_frames, new_frames, "Delete frame", self._refresh_all)
        )

    def _on_frame_move(self, src: int, dst: int) -> None:
        block = self._current_block()
        if block is None or not (0 <= src < len(block.frames)):
            return
        dst = max(0, min(dst, len(block.frames) - 1))
        if src == dst:
            return
        old_frames = list(block.frames)
        new_frames = list(block.frames)
        frame = new_frames.pop(src)
        new_frames.insert(dst, frame)
        self.undo_stack.push(
            ReplaceFramesCommand(self.project, block.type_id, old_frames, new_frames, "Reorder frame", self._refresh_all)
        )

    def _on_frame_export(self, index: int, path: str) -> None:
        block = self._current_block()
        if block is None or not (0 <= index < len(block.frames)):
            return
        block.frames[index].image.save(path)

    def _on_text_config_changed(self, type_id: int, config: TextLayerConfig) -> None:
        block = self.project.blocks.get(type_id)
        if block is None:
            return
        was_enabled = block.text_config is not None and block.text_config.enabled
        block.text_config = config.copy()
        use_black_bg = self.project.compression_version in (1, 2)
        if config.enabled and config.frame_texts:
            block.frames = render_text_frames(block.text_config, opaque_black_bg=use_black_bg)
            if use_black_bg:
                block.black_is_transparent = True
            if (
                not was_enabled
                and block.digit_glyph_offset == 0
                and "0" in config.frame_texts
                and block_schema.compound_digit_count(block.name) is not None
            ):
                block.digit_glyph_offset = config.frame_texts.index("0")
        self._refresh_all()

    def _on_frame_text_changed(self, index: int, text: str) -> None:
        block = self._current_block()
        if block is None or block.text_config is None:
            return
        if not (0 <= index < len(block.text_config.frame_texts)):
            return
        if block.text_config.frame_texts[index] == text:
            return
        block.text_config.frame_texts[index] = text
        use_black_bg = self.project.compression_version in (1, 2)
        if block.text_config.enabled:
            block.frames = render_text_frames(block.text_config, opaque_black_bg=use_black_bg)
            if use_black_bg:
                block.black_is_transparent = True
        self._refresh_all()

    # ---- simulation -------------------------------------------------------
    def _on_sim_changed(self, sim: SimState) -> None:
        self._sync_bg_anim_timer()
        self.canvas.load_project(self.project, sim)

    def _sync_bg_anim_timer(self) -> None:
        sim = self.simulation_panel.state
        blocks_by_name = {b.name: b for b in self.project.blocks.values()}
        for name in ("Background", "Animation"):
            block = blocks_by_name.get(name)
            should_animate = (
                sim.is_live
                and block is not None
                and block.visible
                and block.images_count > 1
                and block.animation_speed > 0
            )
            timer = self._anim_timers.get(name)
            if should_animate:
                interval = max(16, int(round(1000 / block.animation_speed)))
                if timer is None:
                    timer = QTimer(self)
                    timer.timeout.connect(lambda n=name: self._tick_block_animation(n))
                    self._anim_timers[name] = timer
                if not timer.isActive():
                    sim.anim_frames[name] = 0
                    timer.setInterval(interval)
                    timer.start()
                elif timer.interval() != interval:
                    timer.setInterval(interval)
            else:
                if timer is not None and timer.isActive():
                    timer.stop()
                sim.anim_frames.pop(name, None)

    def _tick_block_animation(self, block_name: str) -> None:
        sim = self.simulation_panel.state
        block = next((b for b in self.project.blocks.values() if b.name == block_name), None)
        if block is None or block.images_count <= 1:
            return
        sim.anim_frames[block_name] = (sim.anim_frames.get(block_name, 0) + 1) % block.images_count
        self.canvas.load_project(self.project, sim)

    def _tick_bg_animation(self) -> None:
        sim = self.simulation_panel.state
        if self._bg_anim_start is None:
            self._bg_anim_start = time.monotonic()
        sim.anim_elapsed_ms = int((time.monotonic() - self._bg_anim_start) * 1000)
        self.canvas.load_project(self.project, sim)

    # ---- file operations ----------------------------------------------------
    def _refresh_folder_fonts(self) -> None:
        if self.current_path:
            entries = folder_font_manager.load_folder(Path(self.current_path).parent)
            self.properties_panel.set_folder_fonts(entries, has_folder=True)
        else:
            folder_font_manager.unload()
            self.properties_panel.set_folder_fonts([], has_folder=False)

    def _on_new(self) -> None:
        if not self._confirm_discard_changes():
            return
        dlg = NewProjectDialog(self.device_db, self)
        if not dlg.exec():
            return
        device = dlg.result_device
        self.project = Project(
            header=ProjectHeader(),
            device_name=device.name,
            screen_width=device.width,
            screen_height=device.height,
            compression_version=dlg.result_version,
        )
        self.current_path = None
        self._selected_type_id = None
        self.undo_stack.clear()
        self.undo_stack.setClean()
        self._refresh_folder_fonts()
        self._refresh_all()
        self._update_window_title()

    def _on_open(self) -> None:
        if not self._confirm_discard_changes():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open Clock Face", self._last_open_dir, "UTE Watch Face (*.bin)")
        if not path:
            return
        self._open_path(path)

    def _open_path(self, path: str) -> None:
        try:
            project, report = reader.read_bin(path)
        except Exception as e:
            QMessageBox.critical(self, "Could not open file", str(e))
            return
        try:
            sidecar.load_sidecar(project, path)
        except Exception as e:
            QMessageBox.warning(self, "Sidecar JSON warning", f"Could not load sidecar JSON:\n{e}")
        if report.errors:
            QMessageBox.critical(self, "File has problems", "\n".join(report.errors))
        if report.warnings:
            QMessageBox.warning(self, "Opened with warnings", "\n".join(report.warnings))
        self.project = project
        self.current_path = path
        self._last_open_dir = str(Path(path).parent)
        self._selected_type_id = None
        self.undo_stack.clear()
        self.undo_stack.setClean()
        self._refresh_folder_fonts()
        self._refresh_all()
        self._update_window_title()

    def _on_save(self) -> None:
        if self.current_path is None:
            self._on_save_as()
            return
        self._write_to(self.current_path)

    def _on_save_as(self) -> None:
        default_path = self.current_path or str(Path(self._last_open_dir) / "clockface.bin") if self._last_open_dir else "clockface.bin"
        path, _ = QFileDialog.getSaveFileName(self, "Save Clock Face", default_path, "UTE Watch Face (*.bin)")
        if not path:
            return
        self._write_to(path)

    def _write_to(self, path: str) -> None:
        try:
            writer.write_bin(self.project, path, self.project.compression_version)
        except ValidationError as e:
            QMessageBox.critical(self, "Cannot save", str(e))
            return
        try:
            json_path = sidecar.save_sidecar(self.project, path)
        except Exception as e:
            QMessageBox.warning(self, "Sidecar JSON warning", f"Saved .bin, but could not save sidecar JSON:\n{e}")
            json_path = None
        self.current_path = path
        self._last_open_dir = str(Path(path).parent)
        self.undo_stack.setClean()
        self._refresh_folder_fonts()
        self._update_window_title()
        msg = f"Saved {path} and {json_path.name}" if json_path else f"Saved {path}"
        self.status.showMessage(msg, 4000)

    def _dropped_bin_path(self, event) -> Optional[str]:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile() and url.toLocalFile().lower().endswith(".bin"):
                    return url.toLocalFile()
        return None

    def dragEnterEvent(self, event) -> None:
        if self._dropped_bin_path(event) is not None:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        path = self._dropped_bin_path(event)
        if path is None:
            event.ignore()
            return
        if self._confirm_discard_changes():
            self._open_path(path)
        event.acceptProposedAction()

    def closeEvent(self, event) -> None:
        if self._confirm_discard_changes():
            self._save_settings()
            event.accept()
        else:
            event.ignore()

    def _on_export_preview(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Preview", "preview.png", "PNG (*.png)")
        if not path:
            return
        from ..rendering.renderer import render

        image = render(self.project, self.simulation_panel.state)
        image.save(path)

    def _on_device_manager(self) -> None:
        dlg = DeviceManagerDialog(self.device_db, self)
        if dlg.exec() and dlg.selected_device is not None:
            dev = dlg.selected_device
            self.project.device_name = dev.name
            self.project.screen_width = dev.width
            self.project.screen_height = dev.height
            self._refresh_all()

    def _on_about(self) -> None:
        QMessageBox.information(
            self,
            "About GloryDial Studio",
            "GloryDial Studio\n\n"
            "Open-source watch face editor for UTE/GloryFit-compatible .bin watch faces, with support for multiple devices and compression versions. "
            "Supported Compression Versions: 1, 2, 3, 4.",
        )


def apply_theme(app) -> None:
    app.setStyleSheet(DARK_QSS)
