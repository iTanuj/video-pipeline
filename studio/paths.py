"""Canonical project paths, always resolved from this file rather than the cwd."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
PRODUCTIONS_DIR = ROOT / "productions"
RENDER_DIR = ROOT / "render"
ASSETS_DIR = ROOT / "assets"
