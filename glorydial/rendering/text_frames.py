"""Default frame text definitions and font-to-Frame renderer for non-graphic layers."""

from __future__ import annotations

from typing import Dict, List, Optional

from PIL import Image
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter

from ..model.block import Frame, TextLayerConfig

_DIGITS: List[str] = [str(d) for d in range(10)]

_DEFAULT_TEXTS: Dict[str, List[str]] = {
    "MonthsNames": [
        "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
        "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
    ],
    "DaysOfWeek": ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
    "AmPmText": ["AM", "PM"],
    "CelsiusFahrenheitText": ["°C", "°F"],
    "KmMiText": ["km", "mi"],
    "TimeDelimiter": [":"],
    "DateDelimiter": ["/"],
    "YearDelimiter": ["/"],
    "KilometresDelimiter": ["."],
    "BpmText": ["bpm"],
    "StepsText": ["steps"],
    "CaloriesText": ["kcal"],
    "Percent": ["%"],
}


def default_frame_texts(block_name: str) -> Optional[List[str]]:
    """Return the default frame text list for a non-graphic block, or None."""
    if block_name in _DEFAULT_TEXTS:
        return list(_DEFAULT_TEXTS[block_name])
    if block_name.endswith("Digits"):
        return list(_DIGITS)
    return None


def supports_text_rendering(block_name: str) -> bool:
    return default_frame_texts(block_name) is not None


def _qimage_to_pil_rgba(qimg: QImage) -> Image.Image:
    qimg = qimg.convertToFormat(QImage.Format.Format_RGBA8888)
    ptr = qimg.bits()
    ptr.setsize(qimg.sizeInBytes())
    return Image.frombytes(
        "RGBA",
        (qimg.width(), qimg.height()),
        bytes(ptr),
        "raw",
        "RGBA",
    ).copy()


def render_text_frames(config: TextLayerConfig) -> List[Frame]:
    """Render every entry in ``config.frame_texts`` at a single uniform layer size.

    When ``config.auto_size`` is True, all frames are padded to the widest and
    tallest rendered text in the layer so digits/labels align evenly.
    """
    texts = config.frame_texts
    if not texts:
        return []

    font = QFont(config.font_family)
    font.setPixelSize(max(1, int(config.font_size)))
    metrics = QFontMetrics(font)

    if config.auto_size:
        max_w = 1
        max_h = max(1, metrics.height())
        for text in texts:
            rect = metrics.boundingRect(text)
            max_w = max(max_w, rect.width(), metrics.horizontalAdvance(text))
            max_h = max(max_h, rect.height())
        width, height = max_w, max_h
    else:
        width = max(1, int(config.width))
        height = max(1, int(config.height))

    color = QColor(config.color)
    if not color.isValid():
        color = QColor("#FFFFFF")

    frames: List[Frame] = []
    for text in texts:
        qimg = QImage(width, height, QImage.Format.Format_RGBA8888)
        qimg.fill(Qt.GlobalColor.transparent)
        painter = QPainter(qimg)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setFont(font)
        painter.setPen(color)
        painter.drawText(0, 0, width, height, Qt.AlignmentFlag.AlignCenter, text)
        painter.end()
        frames.append(Frame(_qimage_to_pil_rgba(qimg)))

    return frames
