# GloryDial Studio

<img width="1442" height="1347" alt="Screenshot 2026-11-03 191156" src="https://github.com/user-attachments/assets/de827cee-1bb1-4a3f-9005-801c0d6568ef" />

Open-source watch face editor for UTE/GloryFit-compatible .bin watch faces, with support for multiple devices and compression versions.

GloryDial Studio is designed to provide a more capable and user-friendly alternative to older watch face editing tools such as ClockFaceEdit, while maintaining compatibility with the watch face formats used by real devices.

> **Status:** Early development / actively evolving
---
> **License:** GNU General Public License v3.0

---

## Features

* Create and edit `.bin` watch faces
* Import existing watch face files
* Edit watch face elements and their properties
* Support for digital and analog watch face components
* Watch hands and digit-based time displays
* Image-based watch face elements
* Live watch face preview
* Export `.bin` watch face files
* Compatible with ClockFaceEdit
* Designed to support multiple watch/firmware formats rather than being locked to a single device
* Modern desktop interface built with Python and PyQt6

---

## Editor Behavior & Shortcuts

* **Undo / Redo:** Full `QUndoStack` support via the **Edit** menu (`Undo` / `Redo`) covering block moves (single and multi-block, merging rapid nudges), property edits (single and batch), visibility toggles, block additions/deletions (single and batch), font/text configuration changes (`SetTextConfigCommand`), and frame replacements/reordering.
* **Unsaved-changes tracking:** Window title shows the active filename and dirty marker (`GloryDial Studio — <filename|Untitled>[*]`), with discard confirmation on **New**, **Open**, **Close** (`Ctrl+W`), drag-and-drop open, and window close / **Exit** (`Ctrl+Q`).
* **Canvas zoom, pan & selection:** Use **View → Zoom In / Zoom Out / Actual Size (100%) / Fit Canvas (`Ctrl+1`)**, `Ctrl+Wheel` zoom anchored under the mouse, and middle-mouse drag panning over a checkerboard transparency background. Drag a marquee (`RubberBandDrag`) to multi-select blocks, right-click a block to select it (preserving multi-selection if already selected) and open the shared **Layers** context menu with the selected item name(s) shown at the top, drag or use arrow keys to nudge selected blocks together, press `Delete` to remove selected blocks, `Ctrl+A` to select all, or `Escape` to clear the selection.
* **Selection sync, alignment & status bar readout:** Multi-selection syncs bidirectionally in-place between **Layers** and the canvas without rebuilding the layers tree. Align selected layers directly from the **Edit** menu (**Left**, **Center H**, **Right**, **Top**, **Middle V**, **Bottom**) or the **Align** icon buttons inside **Properties → Position & Timing**. Use the **Align to** radio buttons (**Canvas**, **Selection**, **Key layer**) to control how 2+ selected layers align (when only 1 layer is selected, **Canvas** is auto-selected and **Selection** / **Key layer** are disabled; **Key layer** aligns to the first selected non-background layer). The status bar displays the active selection (`x, y, w×h` for one block or `N blocks selected` for multiple).
* **Drag-and-drop import:** Drop `.bin` files onto the main window to open them, or drop images (`.png`, `.bmp`, `.jpg`, `.jpeg`, `.gif`) onto the **Frames** panel to import frames.
* **Layers panel:** Ordered front-to-back to match the canvas stack (`Preview` at the very top, then hands descending by ID, non-hands descending by ID, and `Background` at the bottom). `Preview` starts hidden (`visible = False`) when opened or added, can be toggled visible to overlay on top of the canvas, and is always included when compiling to `.bin`. Features narrow leftmost **Visible** (eye icon) and **Locked** (lock icon) toggle columns, 16×16 thumbnails (respecting `Digit '0'` frame offset on compound multi-digit blocks) or color-coded category placeholder icons (7-segment `88` for multi-digit, `8` for single-digit, `T` for text/delimiters, filmstrip for `Animation`, clock for hands, image placeholder for graphics, and color swatch for frameless `Background`), matching category-colored block names (or the selected font color when **Use font rendering** is enabled), compact right-aligned `ID` and `Frames` columns, a footer summary (`N blocks · X hidden · Y locked`), and icon action buttons for **Add Block** (whose dialog shares the same category icons and colors), **Duplicate** (clones frames, properties, and text settings into a chosen unused block type, undoable), and **Delete**. Supports multi-selection (`Ctrl+Click`, `Shift+Click`, `Ctrl+A`) for batch visibility/lock toggling, deletion, and editing shared properties in **Properties**. Locked layers cannot be selected, dragged, nudged, aligned, edited, or deleted until unlocked. Hidden layers are dimmed/italicized, excluded from the compiled `.bin` (except `Preview`), and preserved in the sidecar `.json`. Keyboard shortcuts (when focused): `Ctrl+D` (Duplicate), `V` (Toggle Visible), `L` (Toggle Lock), `Delete` (Delete unlocked). Right-click context menu supports **Duplicate block...**, **Duplicate frames from...**, **Solo (hide others)**, **Show / Hide**, **Lock / Unlock**, **Show All**, **Hide All**, **Unlock All**, and **Delete**.
* **Export Preview as PNG:** **File → Export Preview as PNG...** (`Ctrl+Shift+E`) exports all visible canvas layers (excluding `Preview`) and automatically replaces the `Preview` block's frame with the exported image (undoable/redoable). If the chosen filename has no extension, `.png` is appended automatically, and save errors are shown in a dialog instead of crashing.
* **Save / Save As error handling:** If the chosen filename has no extension when saving a watch face (**Save** / **Save As**), `.bin` is appended automatically, and write errors are shown in a dialog instead of crashing.
* **Frames panel:** Drag and drop frame thumbnails horizontally to reorder frames (with visual drop indicator, text-frame sync, and Undo/Redo). Supports multi-selection (`Ctrl+Click`, `Shift+Click`, `Ctrl+A`) for batch **Delete** and **Duplicate** (from another block, undoable). Selecting a frame previews it on the canvas when not in live mode; use the **▶ Play** / **■ Stop** button to preview the selected layer's animation at its calibrated speed. Buttons are automatically enabled/disabled based on whether a block or frame is selected, and all buttons include tooltips. When **Use font rendering** is enabled on a layer, a text field appears directly under each frame thumbnail so you can customize the rendered text per frame.
* **Font / Text layers:** Non-graphic layers (all `*Digits` blocks, `MonthsNames`, `DaysOfWeek`, `AmPmText`, `CelsiusFahrenheitText`, `KmMiText`, delimiters, `BpmText`, `StepsText`, `CaloriesText`, and `Percent`) can be rendered from a font instead of imported images via the **Font / Text layer** section in **Properties**. For a compact layout, controls are grouped side by side: **Source** (`System`/`Folder`) with **Anti-aliasing** (default on, uncheck for crisp pixel fonts), **Font** (with an icon-based **Rescan current .bin folder for fonts** button in Folder mode), **Size** with **Color**, **Background** (`Transparent` / `#RRGGBB`, with a clear `×` button), **Auto size** with **Fit to glyph pixels** (ignore line height), **Align** icon buttons for horizontal (`Left`, `Center`, `Right`, `Justified`) and vertical (`Top`, `Middle`, `Bottom`) alignment defaulting to `Center` / `Middle`, and **Frame** (`W` / `H`). Setting a solid **Background** color fills frames opaquely (in both normal and `tight_bounds` modes) and automatically unchecks **Black is transparent**; clearing it back to transparent automatically re-checks **Black is transparent** (with full undo/redo support). All frames in a layer share a single uniform size—when **Auto size** is enabled, frames are padded to the widest and tallest text in that layer so digits and labels align evenly, and **W / H** are disabled while displaying the actual calculated dimensions; unticking **Auto size** restores the previously stored manual values. Enabling **Fit to glyph pixels (ignore line height)** crops each rendered glyph to its actual non-empty pixel bounds instead of using the font's full line height before aligning it inside the auto or manual frame dimensions. The last used font source, font, size, color, anti-aliasing, tight-bounds, and alignment settings are remembered and pre-filled when switching to another text-capable layer that does not yet have font settings configured. When compiling to **V1/V2** (RGB565 without alpha), transparent text layers (`bg_color` unset) are automatically composited onto an opaque black background and exported with **Black is transparent** enabled; text layers with a solid **Background** color preserve `black_is_transparent = False` and opaque black text on the colored background.
* **Background color (frameless Background layer):** When the `Background` layer has no frames, the **Appearance** section in **Properties** shows a **Background color** picker (with a clear `×` button) that fills the preview canvas and PNG export at `screen_width × screen_height`. Compiling to `.bin` synthesizes a 1-frame solid-color image so the watch displays the color, while the sidecar `.json` persists `background_color` with `frames = []` so it remains color-editable on reload.
* **Weekday frames (preview only):** When `DaysOfWeek` is selected, **Properties** shows a **Weekday frames (preview only)** section with **Monday is at frame** (`0–6`, default `1` for Sunday-first `SUN..SAT` frame orders). This setting is undoable/redoable, preserved when duplicating a block, and persisted in the sidecar `.json` (including hidden blocks) without affecting `.bin` output.
* **Sidecar `.json` persistence:** Saving writes both `<name>.bin` (rendered raster frames for visible layers) and `<name>.json` (font/text layer settings, per-frame text, frameless `Background` color, `weekday_monday_frame`, hidden layers excluded from `.bin`, and locked layer state) alongside it. Opening a `.bin` automatically loads its matching `.json` sidecar if present.
* **Simulation panel:** The **Battery** slider displays a live percentage readout next to the slider. When **Use system time (live)** is checked and the `Background` layer has multiple frames with **Animation Speed** `> 0`, the background animates using the calibrated speed (`1 → 1 FPS`, `100 → 8 FPS`, linearly interpolated `1–100`, and `0.08 × speed` for `>100`, e.g. `200 → 16 FPS`).
* **Toolbar shortcuts & tooltips:** Toolbar actions (**New**, **Open**, **Save**, **Add Block**, **Devices**) include tooltips and keyboard shortcuts.
* **Dock toggles & layout persistence:** Toggle any dock panel (**Layers**, **Properties**, **Simulation**, **Frames**) from the **View** menu. Window geometry, dock/toolbar state, and last open directory are saved across sessions.
* **Stable dock panels:** All dock panels (**Layers**, **Properties**, **Simulation**, and **Frames**) are wrapped in scrollable containers (`QScrollArea`) so switching between blocks does not resize the main preview canvas.
* **Device Manager:** Selecting a device in **Device → Device Manager...** and clicking **OK** applies its name and screen dimensions (`width` × `height`) to the current project and refreshes the canvas.

---

## Project Goals

GloryDial Studio was created to make working with proprietary smart-watch face formats easier.

The project aims to:

1. Provide a modern replacement for older watch face editors.
2. Make `.bin` watch face creation accessible without manually editing binary data.
3. Preserve compatibility with existing watch face tools where possible.
4. Support multiple watch face formats and device variants.
5. Provide accurate previews before transferring a face to a watch.
6. Eventually provide a complete workflow from importing a watch face to editing, previewing, and exporting it.

---

## The Origin of the Tool
This tool was originally made for my K72 Rugged Smartwatch. After further analysis, more devices have been added.
<img width="380" height="439" alt="Screenshot 2026-09-13 121802" src="https://github.com/user-attachments/assets/2f08341b-15b5-42c7-9ac6-f288353a205c" />

---

## File Format

GloryDial Studio works with watch face `.bin` files.

The project was developed through analysis of existing watch face files and the open-source **ClockFaceEdit** implementation.

A `.bin` watch face contains a header followed by the compressed watch face payload.

The known header structure includes:

| Offset |     Size | Description                         |
| -----: | -------: | ----------------------------------- |
| `0x00` |  4 bytes | Opaque file identifier              |
| `0x04` |  4 bytes | Payload length (`file length - 24`) |
| `0x08` |  4 bytes | CRC32 of the payload                |
| `0x0C` |  2 bytes | Watch face width                    |
| `0x0E` | 10 bytes | Remaining header/reserved data      |
| `0x18` |        — | Compressed payload                  |

The original file identifier is preserved when appropriate rather than assuming that every watch face uses the same value.

GloryDial Studio does **not** assume that every `.bin` file uses the same compression or format revision. Different watch face families may use different structures.

---

## Compatibility

One of the project's primary goals is compatibility with existing watch face software.

### ClockFaceEdit (xplorr's watch face tool)

GloryDial Studio's exported `.bin` files have been tested by loading them into ClockFaceEdit.

A generated watch face successfully:

* loaded in ClockFaceEdit
* parsed correctly
* rendered correctly

This provides an important validation point for the generated binary format.

GloryDial Studio is therefore being developed against **real-world compatibility**, rather than relying solely on an assumed or simplified file specification.

xplorr's XDA thread: https://xdaforums.com/t/watchface-tool-editor-for-gloryfitpro-mk68-015-hello-watch-estg.4704442/

---

## Watch Face Elements

The format can contain different types of watch face components, including elements such as:

* Hours
* Minutes
* Seconds
* Hour digits
* Minute digits
* Second digits
* Images
* Animated image sequences
* Analog hands
* Other format-specific elements

Analog hand objects may contain information such as:

* Position
* Animation speed
* Image index
* Number of images
* Transparency settings
* Full hand length
* Hand length toward the center
* Hand width

The exact available elements depend on the watch face format being edited.

---

## Technology

GloryDial Studio is written in:

* **Python**
* **PyQt6**

The application is designed as a native desktop application rather than a web-based editor.

---

## Development Status

GloryDial Studio is currently under active development. While most functionalities work, some features may not work properly.

## Building / Running

### Requirements

* Python 3.10
* PyQt6
* Required Python dependencies listed by the project

Clone the repository:

```bash
git clone https://github.com/coolsteel712/GloryDial-Studio.git
cd GloryDial-Studio
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python main.py
```

> The repository structure and dependencies may change during development.

---

## Important Notes

GloryDial Studio works with proprietary watch face formats.

The format documentation is based on:

* Reverse engineering
* Analysis of real watch face files
* Existing open-source implementations
* Compatibility testing
* Empirical testing with physical hardware

Because these formats are not necessarily publicly documented by the original manufacturers, some portions of the format may remain undocumented or may differ between devices and firmware versions.

**Always keep backups of your original watch face files.**

---

## Contributing

Contributions are welcome.

Useful contributions include:

* Reverse engineering additional watch face formats
* Adding support for new devices
* Improving binary parsing
* Improving rendering accuracy
* Testing exported watch faces
* Fixing bugs
* Improving the editor UI
* Improving documentation

When adding support for a new format, please provide as much information as possible about the source files, device, firmware version, and observed behavior.

---

## License

GloryDial Studio is licensed under the:

**GNU General Public License v3.0 (GPL-3.0)**

You are free to use, study, modify, and redistribute the software under the terms of the GPL-3.0 license.

See [`LICENSE`](LICENSE) for the complete license text.

---

## Disclaimer

GloryDial Studio is an independent open-source project.

It is **not affiliated with, endorsed by, or sponsored by** Shenzhen Ultra Easy Technology Co., Ltd.

Use the software and custom watch faces at your own risk. Improperly constructed watch face files may fail to load or may be rejected by the watch's companion application.

---

## Project

**GloryDial Studio**
Open-source watch face creation and editing for `.bin` smart-watch faces.

Built for experimentation, reverse engineering, compatibility, and customization.
