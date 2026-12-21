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
- **Animated background preview:** When **Use system time (live)** is enabled in the **Simulation** panel and the `Background` block has multiple frames with `animation_speed > 0`, the canvas animates the background frames according to the selected speed (FPS).
- **Font-rendered non-graphic layers:** Added `TextLayerConfig` in [block.py](glorydial/model/block.py), default frame texts and uniform-size Qt-to-Pillow rendering in [text_frames.py](glorydial/rendering/text_frames.py), and a **Font / Text layer** group box in [properties.py](glorydial/ui/properties.py) (font family, pixel font size, color picker, **Auto size** padded to the widest/tallest frame, or fixed **Width / Height**).
- **Per-frame text fields:** Added a `QLineEdit` directly under each frame thumbnail in [timeline.py](glorydial/ui/timeline.py) when font rendering is enabled on the selected layer.
- **Sidecar `.json` save/load:** Added [sidecar.py](glorydial/formats/sidecar.py) so saving writes both `<name>.bin` and `<name>.json`, and opening a `.bin` automatically restores matching text-layer settings if the `.json` sidecar exists.
- **Anti-aliasing toggle for text layers:** Added `antialias: bool = True` to `TextLayerConfig` in [block.py](glorydial/model/block.py), persisted in [sidecar.py](glorydial/formats/sidecar.py), exposed as an **Anti-aliasing** checkbox in [properties.py](glorydial/ui/properties.py), and wired into `render_text_frames()` in [text_frames.py](glorydial/rendering/text_frames.py) (`QFont.StyleStrategy.NoAntialias` + `TextAntialiasing = False` when unchecked) for crisp pixel-font rendering.
- **Solid background color for frameless `Background` layer:** Added `background_color`, `uses_background_color`, and `solid_background_image(width, height)` on `Block` in [block.py](glorydial/model/block.py), plus a **Background color** picker (with a clear `×` button) in the **Appearance** section of [properties.py](glorydial/ui/properties.py) when `Background` (`type_id == 17`) has no frames (undoable via `SetPropertyCommand`). Rendered at `screen_width × screen_height` in [canvas.py](glorydial/ui/canvas.py) and [renderer.py](glorydial/rendering/renderer.py), synthesized as a 1-frame solid-color image when compiling `.bin` in [writer.py](glorydial/formats/writer.py), and persisted/restored with `frames = []` in [sidecar.py](glorydial/formats/sidecar.py).
- **Frames drag-and-drop reordering & multi-selection:** Added `FrameListWidget` in [timeline.py](glorydial/ui/timeline.py) with horizontal drag-and-drop reordering (visual drop indicator, `frame_texts` sync via `ReplaceFramesCommand`, and Undo/Redo), `ExtendedSelection` (`Ctrl+Click`, `Shift+Click`, `Ctrl+A`) for batch deletion and duplication, frame selection preview on the canvas when not in live mode (`SimState.frame_overrides`), and a per-layer **▶ Play** / **■ Stop** toggle button using calibrated playback speed.
- **Multi-selection across Layers, Canvas & Properties:** Enabled `ExtendedSelection` in [layers.py](glorydial/ui/layers.py) (with in-place `select_blocks()`, `Ctrl+A`, and multi-select context menu) and `RubberBandDrag` marquee multi-selection in [canvas.py](glorydial/ui/canvas.py) (with batch drag/arrow-key nudging, `Delete`, `Ctrl+A`, and `Escape`). Added `show_blocks()` in [properties.py](glorydial/ui/properties.py) with tristate checkboxes, mixed-value tooltips, and per-field `text_field_changed` batch updates for shared properties (position, animation speed, black-is-transparent, font source/family/size, color, anti-aliasing, auto-size, width/height).
- **Batch & text undo commands:** Added `MoveBlocksCommand`, `SetBlocksPropertyCommand`, `DeleteBlocksCommand`, and `SetTextConfigCommand` in [undo_commands.py](glorydial/ui/undo_commands.py), plus `frame_texts` support in `ReplaceFramesCommand`.
- **Layer alignment & status bar readout:** Added **Edit → Align** actions (`Left`, `Center H`, `Right`, `Top`, `Middle V`, `Bottom`) and a status bar selection readout (`x, y, w×h` or `N blocks selected`) in [main_window.py](glorydial/ui/main_window.py).
- **Calibrated animation speed helper:** Added `animation_speed_to_fps(speed)` in [simulation.py](glorydial/rendering/simulation.py) (`1 → 1 FPS`, `100 → 8 FPS`, linearly interpolated `1–100`, `>100` scaled at `0.08 × speed`, e.g. `200 → 16 FPS`).

### Changed
- **Auto size width/height & remembered font settings** in [properties.py](glorydial/ui/properties.py): When **Auto size** is checked, **Width** and **Height** are muted (disabled) and display the actual calculated frame dimensions (`block.width` / `block.height`) while preserving the stored manual values in `TextLayerConfig` to restore when unticked. `PropertiesPanel` also remembers the last used font source, font, size, and color and pre-fills them when selecting another text-capable layer with no `text_config` yet.
- **Layers ↔ Canvas selection sync** via `WatchCanvasView.select_block(type_id)` with a signal suppression guard.
- **Frames panel button states** now disable `Import...` when no block is selected and disable `Replace...`, `Duplicate`, `Delete`, and `Export...` when no frame is selected.
- **Canvas checkerboard background** now paints a tiled `QPixmap` (`QColor(30, 31, 36)` / `QColor(46, 48, 56)`) via `QBrush` for clearer transparency preview.
- Removed the confirmation dialog when deleting a block from the Layers panel (both `Delete` key and right-click menu).
- Wrapped all dock panels (**Layers**, **Properties**, **Simulation**, and **Frames**) in `QScrollArea` so switching between blocks no longer resizes the main preview canvas.
- Updated [README.md](README.md) with an **Editor Behavior & Shortcuts** section.

### Fixed
- Fixed a Qt teardown `NameError` by connecting `undo_stack.cleanChanged` directly to `MainWindow._update_window_title` instead of a lambda closure.
- Fixed small pixel font distortion on **V1/V2** exports in [writer.py](glorydial/formats/writer.py) by alpha-compositing enabled text layers onto an explicit opaque black background before RGB565 packing and setting `black_is_transparent = True` in the compiled descriptor.
- Fixed **Device → Device Manager...** so clicking **OK** with a device selected applies its name and screen dimensions to the current project and refreshes the canvas.
- Fixed Compression **V2** RLE pixel corruption in `_LineEncoder.packing_chain_pixels()` ([rle.py](glorydial/formats/rle.py)) where consecutive runs of the same length with `repeat > 1` (e.g. glyph holes such as `"D"` in `DaysOfWeek` / `MonthsNames`) read a contiguous slice instead of stepping by `repeat * 2` bytes per run, filling holes with neighboring pixel colors.
