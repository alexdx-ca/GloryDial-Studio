# Changelog

All notable changes to GloryDial Studio will be documented in this file.

## [Unreleased]

### Added
- **Undo / Redo (`QUndoStack`)** via [undo_commands.py](glorydial/ui/undo_commands.py) with `MoveBlockCommand` (merges rapid nudges), `SetPropertyCommand`, `ToggleVisibilityCommand`, `AddBlockCommand`, `DeleteBlockCommand`, and `ReplaceFramesCommand`, wired into the **Edit** menu (`Undo` / `Redo`).
- **Unsaved-changes tracking** with active filename and dirty indicator in the window title (`GloryDial Studio — <filename|Untitled>[*]`) and discard confirmation prompts on New, Open, drag-and-drop open, and close.
- **Canvas zoom & pan** with `Ctrl+Wheel` zoom anchored under the mouse, middle-mouse drag panning, and **View** menu actions (`Zoom In`, `Zoom Out`, `Actual Size (100%)`, and `Fit Canvas` / `Ctrl+1`).
- **Drag-and-drop import** for `.bin` files on the main window and image files (`.png`, `.bmp`, `.jpg`, `.jpeg`, `.gif`) on the **Frames** panel.
- **Frame duplication** from another block via `LayersPanel.duplicate_requested` (`QInputDialog.getItem` picker pushing `ReplaceFramesCommand`).
- **View menu dock toggles & layout persistence** using `QSettings("GloryDial", "GloryDialStudio")` to save/restore window geometry, dock/toolbar state, and last open directory.
- **Live Battery slider readout** in the **Simulation** panel.
- **Tooltips & keyboard shortcuts** on toolbar actions (**New**, **Open**, **Save**, **Add Block**, **Devices**) and **Frames** panel buttons, plus a `Delete` shortcut in the **Frames** list.
- UI/UX test suite in [test_ui_ux.py](tests/test_ui_ux.py) covering undo/redo, dirty flag tracking, Layers-to-Canvas selection sync, and canvas zoom/fit state.
- Layers panel: press `Delete` to remove the selected block immediately without using the context menu.
- **Animated background preview:** When **Use system time (live)** is enabled in the **Simulation** panel and the `Background` block has multiple frames with `animation_speed > 0`, the canvas animates the background frames according to the selected speed (ms per frame).

### Changed
- **Layers ↔ Canvas selection sync** via `WatchCanvasView.select_block(type_id)` with a signal suppression guard.
- **Frames panel button states** now disable `Import...` when no block is selected and disable `Replace...`, `Duplicate`, `Delete`, and `Export...` when no frame is selected.
- **Canvas checkerboard background** now paints a tiled `QPixmap` (`QColor(30, 31, 36)` / `QColor(46, 48, 56)`) via `QBrush` for clearer transparency preview.
- Removed the confirmation dialog when deleting a block from the Layers panel (both `Delete` key and right-click menu).
- Wrapped all dock panels (**Layers**, **Properties**, **Simulation**, and **Frames**) in `QScrollArea` so switching between blocks no longer resizes the main preview canvas.
- Updated [README.md](README.md) with an **Editor Behavior & Shortcuts** section.

### Fixed
- Fixed a Qt teardown `NameError` by connecting `undo_stack.cleanChanged` directly to `MainWindow._update_window_title` instead of a lambda closure.
- Fixed **Device → Device Manager...** so clicking **OK** with a device selected applies its name and screen dimensions to the current project and refreshes the canvas.
