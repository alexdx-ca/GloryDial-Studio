"""Unit/UI tests for Undo/Redo, dirty tracking, zoom/pan, and selection sync."""

import os

import pytest

QtWidgets = pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication

from glorydial.formats import reader

SAMPLE = os.path.join(os.path.dirname(__file__), "Double Circle.bin")

_app = None


def _get_app():
    global _app
    if _app is None:
        _app = QApplication.instance() or QApplication([])
    return _app


def _make_window():
    _get_app()
    from glorydial.ui.main_window import MainWindow

    win = MainWindow()
    project, _ = reader.read_bin(SAMPLE)
    win.project = project
    win.current_path = SAMPLE
    win.undo_stack.clear()
    win.undo_stack.setClean()
    win._refresh_all()
    win._update_window_title()
    return win


def test_undo_redo_move_block():
    win = _make_window()
    orig = (win.project.blocks[1].x, win.project.blocks[1].y)
    win._on_block_moved(1, orig[0] + 10, orig[1] + 5)
    assert (win.project.blocks[1].x, win.project.blocks[1].y) == (orig[0] + 10, orig[1] + 5)
    assert not win.undo_stack.isClean()
    assert win.windowTitle().endswith("*")

    win.undo_stack.undo()
    assert (win.project.blocks[1].x, win.project.blocks[1].y) == orig
    assert win.undo_stack.isClean()
    assert not win.windowTitle().endswith("*")

    win.undo_stack.redo()
    assert (win.project.blocks[1].x, win.project.blocks[1].y) == (orig[0] + 10, orig[1] + 5)


def test_undo_redo_property_and_visibility():
    win = _make_window()
    orig_speed = win.project.blocks[1].animation_speed
    win._on_property_changed(1, "animation_speed", orig_speed + 7)
    assert win.project.blocks[1].animation_speed == orig_speed + 7
    win.undo_stack.undo()
    assert win.project.blocks[1].animation_speed == orig_speed

    orig_vis = win.project.blocks[1].visible
    win._on_visibility_toggled(1, not orig_vis)
    assert win.project.blocks[1].visible is (not orig_vis)
    win.undo_stack.undo()
    assert win.project.blocks[1].visible is orig_vis


def test_undo_redo_delete_block():
    win = _make_window()
    assert 1 in win.project.blocks
    win._on_delete_block(1)
    assert 1 not in win.project.blocks
    win.undo_stack.undo()
    assert 1 in win.project.blocks
    win.undo_stack.redo()
    assert 1 not in win.project.blocks


def test_layers_selection_syncs_to_canvas():
    win = _make_window()
    win._on_layers_selected(1)
    assert win.canvas._scene.selected_type_id() == 1


def test_canvas_zoom_and_fit():
    win = _make_window()
    assert win.canvas._fit_mode is True
    win.canvas.zoom_in()
    assert win.canvas._fit_mode is False
    assert win.canvas._zoom_factor > 1.0
    win.canvas.zoom_out()
    assert abs(win.canvas._zoom_factor - 1.0) < 1e-6
    win.canvas.reset_zoom()
    assert win.canvas._fit_mode is False
    assert win.canvas._zoom_factor == 1.0
    win.canvas.fit_to_view()
    assert win.canvas._fit_mode is True


def test_save_clears_dirty_flag(tmp_path):
    win = _make_window()
    win._on_block_moved(1, 50, 60)
    assert not win.undo_stack.isClean()
    out = str(tmp_path / "saved.bin")
    win._write_to(out)
    assert win.undo_stack.isClean()
    assert not win.windowTitle().endswith("*")
