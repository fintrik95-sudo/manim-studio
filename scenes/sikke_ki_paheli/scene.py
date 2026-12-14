from __future__ import annotations

import sys
from pathlib import Path

_BUNDLE_DIR = str(Path(__file__).resolve().parent)
if _BUNDLE_DIR not in sys.path:
    sys.path.insert(0, _BUNDLE_DIR)

from manim import *
from common import BG, sync_to
import part_1
import part_2
import part_3


class SikkeKiPaheliScene(Scene):
    """Autonomous ManimCE scene generated from Whisper timestamps."""

    def construct(self) -> None:
        self.camera.background_color = BG
        part_1.render(self)
        part_2.render(self)
        part_3.render(self)
        sync_to(self, 321.12)
