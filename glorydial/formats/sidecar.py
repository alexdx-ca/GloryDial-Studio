"""Sidecar JSON persistence for editor-only metadata (font-rendered text layers)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from ..model.block import Project, TextLayerConfig
from ..rendering.text_frames import folder_font_manager, render_text_frames


def sidecar_path(bin_path: str) -> Path:
    return Path(bin_path).with_suffix(".json")


def save_sidecar(project: Project, bin_path: str) -> Path:
    """Save text-layer metadata to ``<stem>.json`` next to ``bin_path``."""
    out_path = sidecar_path(bin_path)
    text_layers: Dict[str, Dict[str, Any]] = {}
    for type_id, block in project.blocks.items():
        if block.text_config is None:
            continue
        cfg = block.text_config
        text_layers[str(type_id)] = {
            "enabled": cfg.enabled,
            "font_source": cfg.font_source,
            "font_file": cfg.font_file,
            "font_family": cfg.font_family,
            "font_size": cfg.font_size,
            "color": cfg.color,
            "antialias": cfg.antialias,
            "auto_size": cfg.auto_size,
            "tight_bounds": cfg.tight_bounds,
            "h_align": cfg.h_align,
            "v_align": cfg.v_align,
            "width": cfg.width,
            "height": cfg.height,
            "frame_texts": list(cfg.frame_texts),
        }

    payload: Dict[str, Any] = {
        "version": 1,
        "text_layers": text_layers,
    }
    bg = project.background_block()
    if bg is not None and bg.uses_background_color:
        payload["background_color"] = bg.background_color
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
    return out_path


def load_sidecar(project: Project, bin_path: str) -> bool:
    """Load text-layer metadata from ``<stem>.json`` if it exists.

    Returns True if a sidecar file was found and loaded.
    """
    in_path = sidecar_path(bin_path)
    if not in_path.exists():
        return False

    folder_font_manager.load_folder(Path(bin_path).parent)

    with open(in_path, "r", encoding="utf-8") as fh:
        payload = json.load(fh)

    bg_color = payload.get("background_color")
    if isinstance(bg_color, str) and bg_color:
        bg = project.background_block()
        if bg is not None:
            bg.background_color = bg_color
            bg.frames = []

    text_layers = payload.get("text_layers", {})
    if not isinstance(text_layers, dict):
        return bool(bg_color)

    for type_id_str, raw in text_layers.items():
        try:
            type_id = int(type_id_str)
        except ValueError:
            continue
        block = project.blocks.get(type_id)
        if block is None or not isinstance(raw, dict):
            continue
        cfg = TextLayerConfig(
            enabled=bool(raw.get("enabled", False)),
            font_source=str(raw.get("font_source", "system")),
            font_file=str(raw.get("font_file", "")),
            font_family=str(raw.get("font_family", "Sans Serif")),
            font_size=int(raw.get("font_size", 32)),
            color=str(raw.get("color", "#FFFFFF")),
            antialias=bool(raw.get("antialias", True)),
            auto_size=bool(raw.get("auto_size", True)),
            tight_bounds=bool(raw.get("tight_bounds", False)),
            h_align=str(raw.get("h_align", "center")),
            v_align=str(raw.get("v_align", "middle")),
            width=int(raw.get("width", 0)),
            height=int(raw.get("height", 0)),
            frame_texts=[str(t) for t in raw.get("frame_texts", [])],
        )
        block.text_config = cfg
        use_black_bg = project.compression_version in (1, 2)
        if cfg.enabled and cfg.frame_texts:
            block.frames = render_text_frames(cfg, opaque_black_bg=use_black_bg)
            if use_black_bg:
                block.black_is_transparent = True

    return True
