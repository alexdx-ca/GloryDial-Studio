"""Property inspector - editable fields mirror ListViewEdit.java exactly:
X, Y, AnimationSpeed, BlackIsTransparent, and (hands only) ArrowFullLength /
ArrowLengthToCenter / ArrowWidth.
"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QFontComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..model.block import Block, TextLayerConfig
from ..model import block_schema
from ..rendering.text_frames import default_frame_texts, supports_text_rendering


class PropertiesPanel(QWidget):
    property_changed = pyqtSignal(int, str, object)  # type_id, field name, value
    text_config_changed = pyqtSignal(int, object)  # type_id, TextLayerConfig

    def __init__(self, parent=None):
        super().__init__(parent)
        self._type_id: Optional[int] = None
        self._block: Optional[Block] = None
        self._text_color: str = "#FFFFFF"
        self._updating = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        self.title = QLabel("No block selected")
        self.title.setStyleSheet("font-weight: 600; font-size: 15px;")
        layout.addWidget(self.title)

        self.subtitle = QLabel("")
        self.subtitle.setStyleSheet("color: #9a9ba3;")
        layout.addWidget(self.subtitle)

        general_box = QGroupBox("Position && Timing")
        form = QFormLayout(general_box)
        self.x_spin = self._make_spin(-20000, 20000)
        self.y_spin = self._make_spin(-20000, 20000)
        self.anim_spin = self._make_spin(0, 65535)
        form.addRow("X", self.x_spin)
        form.addRow("Y", self.y_spin)
        form.addRow("Animation Speed", self.anim_spin)
        layout.addWidget(general_box)

        appearance_box = QGroupBox("Appearance")
        form2 = QFormLayout(appearance_box)
        self.black_transparent_check = QCheckBox("Black is transparent")
        self.black_transparent_check.stateChanged.connect(
            lambda v: self._emit("black_is_transparent", bool(v))
        )
        form2.addRow(self.black_transparent_check)
        layout.addWidget(appearance_box)

        self.arrow_box = QGroupBox("Hand geometry (ArrowInfo)")
        form3 = QFormLayout(self.arrow_box)
        self.arrow_full_spin = self._make_spin(0, 255)
        self.arrow_center_spin = self._make_spin(0, 255)
        self.arrow_width_spin = self._make_spin(0, 255)
        form3.addRow("Arrow Full Length", self.arrow_full_spin)
        form3.addRow("Arrow Length To Center", self.arrow_center_spin)
        form3.addRow("Arrow Width", self.arrow_width_spin)
        layout.addWidget(self.arrow_box)

        self.digit_box = QGroupBox("Digit glyph pool (preview only)")
        form4 = QFormLayout(self.digit_box)
        self.digit_offset_spin = self._make_spin(-255, 255)
        form4.addRow("Digit '0' is at frame", self.digit_offset_spin)
        digit_hint = QLabel(
            "The file format doesn't record where '0' sits in this\n"
            "block's shared glyph pool - compare against the Frames\n"
            "strip below and adjust if digits look wrong. This only\n"
            "affects the live preview, never the saved .bin."
        )
        digit_hint.setStyleSheet("color: #9a9ba3; font-size: 11px;")
        digit_hint.setWordWrap(True)
        form4.addRow(digit_hint)
        layout.addWidget(self.digit_box)

        self.text_box = QGroupBox("Font / Text layer")
        form5 = QFormLayout(self.text_box)
        self.text_enabled_check = QCheckBox("Use font rendering")
        self.text_enabled_check.stateChanged.connect(self._on_text_config_changed)
        form5.addRow(self.text_enabled_check)

        self.text_font_combo = QFontComboBox()
        self.text_font_combo.currentFontChanged.connect(self._on_text_config_changed)
        form5.addRow("Font", self.text_font_combo)

        self.text_size_spin = QSpinBox()
        self.text_size_spin.setRange(1, 500)
        self.text_size_spin.setSuffix(" px")
        self.text_size_spin.valueChanged.connect(self._on_text_config_changed)
        form5.addRow("Font size", self.text_size_spin)

        self.text_color_btn = QPushButton("#FFFFFF")
        self.text_color_btn.clicked.connect(self._on_pick_text_color)
        form5.addRow("Color", self.text_color_btn)

        self.text_auto_size_check = QCheckBox("Auto size (pad to largest)")
        self.text_auto_size_check.stateChanged.connect(self._on_text_config_changed)
        form5.addRow(self.text_auto_size_check)

        self.text_width_spin = QSpinBox()
        self.text_width_spin.setRange(1, 2000)
        self.text_width_spin.setSuffix(" px")
        self.text_width_spin.valueChanged.connect(self._on_text_config_changed)
        form5.addRow("Width", self.text_width_spin)

        self.text_height_spin = QSpinBox()
        self.text_height_spin.setRange(1, 2000)
        self.text_height_spin.setSuffix(" px")
        self.text_height_spin.valueChanged.connect(self._on_text_config_changed)
        form5.addRow("Height", self.text_height_spin)

        layout.addWidget(self.text_box)
        self.text_box.setVisible(False)

        layout.addStretch(1)
        self.setEnabled(False)

    def _make_spin(self, lo: int, hi: int) -> QSpinBox:
        s = QSpinBox()
        s.setRange(lo, hi)
        s.valueChanged.connect(self._on_spin_changed)
        return s

    def _emit(self, field: str, value) -> None:
        if self._updating or self._type_id is None:
            return
        self.property_changed.emit(self._type_id, field, value)

    def _on_spin_changed(self, _value: int) -> None:
        if self._updating or self._type_id is None:
            return
        sender = self.sender()
        mapping = {
            self.x_spin: "x",
            self.y_spin: "y",
            self.anim_spin: "animation_speed",
            self.arrow_full_spin: "arrow_full_length",
            self.arrow_center_spin: "arrow_length_to_center",
            self.arrow_width_spin: "arrow_width",
            self.digit_offset_spin: "digit_glyph_offset",
        }
        field = mapping.get(sender)
        if field:
            self.property_changed.emit(self._type_id, field, sender.value())

    def _on_pick_text_color(self) -> None:
        if self._type_id is None:
            return
        initial = QColor(self._text_color)
        color = QColorDialog.getColor(initial, self, "Select text color")
        if color.isValid():
            self._text_color = color.name().upper()
            self._update_color_button()
            self._on_text_config_changed()

    def _update_color_button(self) -> None:
        self.text_color_btn.setText(self._text_color)
        self.text_color_btn.setStyleSheet(
            f"background-color: {self._text_color}; color: {'#000000' if QColor(self._text_color).lightness() > 128 else '#FFFFFF'};"
        )

    def _update_text_controls_enabled(self) -> None:
        enabled = self.text_enabled_check.isChecked()
        auto_size = self.text_auto_size_check.isChecked()
        for w in (
            self.text_font_combo,
            self.text_size_spin,
            self.text_color_btn,
            self.text_auto_size_check,
        ):
            w.setEnabled(enabled)
        self.text_width_spin.setEnabled(enabled and not auto_size)
        self.text_height_spin.setEnabled(enabled and not auto_size)

    def _on_text_config_changed(self, *_args) -> None:
        if self._updating or self._type_id is None or self._block is None:
            return
        self._update_text_controls_enabled()
        existing = self._block.text_config
        texts = (
            list(existing.frame_texts)
            if existing is not None and existing.frame_texts
            else (default_frame_texts(self._block.name) or [""])
        )
        cfg = TextLayerConfig(
            enabled=self.text_enabled_check.isChecked(),
            font_family=self.text_font_combo.currentFont().family(),
            font_size=self.text_size_spin.value(),
            color=self._text_color,
            auto_size=self.text_auto_size_check.isChecked(),
            width=self.text_width_spin.value(),
            height=self.text_height_spin.value(),
            frame_texts=texts,
        )
        self.text_config_changed.emit(self._type_id, cfg)

    def show_block(self, block: Optional[Block]) -> None:
        self._updating = True
        try:
            self._block = block
            if block is None:
                self._type_id = None
                self.title.setText("No block selected")
                self.subtitle.setText("")
                self.text_box.setVisible(False)
                self.setEnabled(False)
                return
            self.setEnabled(True)
            self._type_id = block.type_id
            self.title.setText(block.name)
            self.subtitle.setText(
                f"Type ID {block.type_id} · {block.images_count} frame(s) · "
                f"{block.width}x{block.height}"
            )
            self.x_spin.setValue(block.x)
            self.y_spin.setValue(block.y)
            self.anim_spin.setValue(block.animation_speed)
            self.black_transparent_check.setChecked(block.black_is_transparent)
            self.arrow_box.setVisible(block.is_hand)
            if block.is_hand:
                self.arrow_full_spin.setValue(block.arrow_full_length)
                self.arrow_center_spin.setValue(block.arrow_length_to_center)
                self.arrow_width_spin.setValue(block.arrow_width)

            is_compound = block_schema.compound_digit_count(block.name) is not None
            self.digit_box.setVisible(is_compound)
            if is_compound:
                self.digit_offset_spin.setValue(block.digit_glyph_offset)

            can_text = supports_text_rendering(block.name) or block.text_config is not None
            self.text_box.setVisible(can_text)
            if can_text:
                cfg = block.text_config
                if cfg is None:
                    self.text_enabled_check.setChecked(False)
                    self.text_font_combo.setCurrentFont(QFont("Sans Serif"))
                    self.text_size_spin.setValue(32)
                    self._text_color = "#FFFFFF"
                    self.text_auto_size_check.setChecked(True)
                    self.text_width_spin.setValue(max(1, block.width or 40))
                    self.text_height_spin.setValue(max(1, block.height or 40))
                else:
                    self.text_enabled_check.setChecked(cfg.enabled)
                    self.text_font_combo.setCurrentFont(QFont(cfg.font_family))
                    self.text_size_spin.setValue(max(1, cfg.font_size))
                    self._text_color = cfg.color or "#FFFFFF"
                    self.text_auto_size_check.setChecked(cfg.auto_size)
                    self.text_width_spin.setValue(max(1, cfg.width or block.width or 40))
                    self.text_height_spin.setValue(max(1, cfg.height or block.height or 40))
                self._update_color_button()
                self._update_text_controls_enabled()
        finally:
            self._updating = False
