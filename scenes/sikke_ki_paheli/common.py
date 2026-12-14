from __future__ import annotations

from pathlib import Path
from manim import *


# -------------------------------------------------------------------------
# Dynamic Assets Path Resolution
# -------------------------------------------------------------------------
def _resolve_assets_dir() -> Path:
    cur = Path(__file__).resolve().parent
    for p in [cur, *cur.parents]:
        candidate = p / "assets"
        if candidate.is_dir():
            return candidate
    return cur / "assets"


ASSETS_DIR: Path = _resolve_assets_dir()
ICONS_DIR: Path = ASSETS_DIR / "icons"
SFX_DIR: Path = ASSETS_DIR / "sfx"


# -------------------------------------------------------------------------
# Color Palette (Dark Slate / 3Blue1Brown Educational Aesthetic)
# -------------------------------------------------------------------------
BG: str = "#0b0f17"  # Deep dark slate background
CARD: str = "#151b27"  # Slightly elevated card surface
BORDER: str = "#263244"  # Subtle structural outline
TEXT_MAIN: str = "#f0f4fc"  # High-contrast off-white
TEXT_MUTED: str = "#8b9bb4"  # Secondary informational grey

ACCENT_BLUE: str = "#4ba3ff"  # Clear electric blue
ACCENT_GREEN: str = "#34d399"  # Vibrant success emerald
ACCENT_RED: str = "#f87171"  # Alert crimson / witness marker
ACCENT_AMBER: str = "#fbbf24"  # Polished coin gold
ACCENT_PURPLE: str = "#c084fc"  # Deep accent lavender
ACCENT_CYAN: str = "#38bdf8"  # Kinetic path / trajectory cyan


# -------------------------------------------------------------------------
# Typography Standards
# -------------------------------------------------------------------------
FONT_EN: str = "Inter"
FONT_HI: str = "Noto Sans Devanagari"


# -------------------------------------------------------------------------
# Frame & Safe Layout Boundaries
# -------------------------------------------------------------------------
SAFE_X: float = 6.2
SAFE_Y: float = 3.3


# -------------------------------------------------------------------------
# Playback Sync & Cleanup Helpers
# -------------------------------------------------------------------------
def sync_to(scene: Scene, target_time: float) -> None:
    """Monotonically advance the scene to match audio timestamps."""
    dt = target_time - scene.renderer.time
    if dt > 0.02:
        scene.wait(dt)


def clear_stage(scene: Scene, run_time: float = 0.5) -> None:
    """
    Recursively detaches updaters and fades out all active drawable mobjects,
    preventing state bleed and visual collisions between scenes.
    """
    for m in list(scene.mobjects):
        for sub in m.get_family():
            sub.clear_updaters()

    to_fade = [
        m
        for m in scene.mobjects
        if not isinstance(m, ValueTracker)
        and (len(m.submobjects) > 0 or len(m.points) > 0)
    ]

    if to_fade:
        scene.play(FadeOut(VGroup(*to_fade)), run_time=run_time)

    scene.clear()


# -------------------------------------------------------------------------
# Icon & Asset Loading
# -------------------------------------------------------------------------
def load_icon(
    filename: str,
    height: float = 0.55,
    color: str = ACCENT_BLUE,
) -> VMobject:
    """
    Loads a Lucide stroke icon from assets/icons/, sets stroke styling, and strips fill.
    Gracefully falls back to a neat stylized geometric ring if unavailable.
    """
    path = ICONS_DIR / filename
    if path.exists():
        try:
            icon = SVGMobject(str(path))
            icon.set_fill(opacity=0)
            icon.set_stroke(color=color, width=2.6)
            icon.height = height
            return icon
        except Exception:
            pass

    fallback = Circle(radius=height / 2, color=color, stroke_width=2.4)
    fallback.set_fill(opacity=0)
    return fallback


# -------------------------------------------------------------------------
# Text Helpers (Pango-backed, safe for Hindi & English)
# -------------------------------------------------------------------------
def txt_en(
    s: str,
    size: int = 26,
    color: str = TEXT_MAIN,
    weight=NORMAL,
    max_width: float | None = None,
) -> Text:
    """Standard English / numerical text using Inter font."""
    t = Text(s, font=FONT_EN, font_size=size, color=color, weight=weight)
    if max_width is not None and t.width > max_width and t.width > 1e-6:
        t.scale_to_fit_width(max_width)
    return t


def txt_hi(
    s: str,
    size: int = 24,
    color: str = TEXT_MAIN,
    weight=NORMAL,
    max_width: float | None = None,
) -> Text:
    """Standard Hindi Devanagari text using Noto Sans Devanagari."""
    t = Text(s, font=FONT_HI, font_size=size, color=color, weight=weight)
    if max_width is not None and t.width > max_width and t.width > 1e-6:
        t.scale_to_fit_width(max_width)
    return t


# -------------------------------------------------------------------------
# UI & Layout Containers
# -------------------------------------------------------------------------
def card(
    width: float,
    height: float,
    stroke: str = BORDER,
    fill: str = CARD,
    corner_radius: float = 0.16,
    stroke_width: float = 1.6,
    fill_opacity: float = 0.94,
) -> RoundedRectangle:
    """Creates a sleek, rounded background container card."""
    return RoundedRectangle(
        corner_radius=corner_radius,
        width=width,
        height=height,
        stroke_color=stroke,
        stroke_width=stroke_width,
        fill_color=fill,
        fill_opacity=fill_opacity,
    )


def badge(
    label: str,
    icon_name: str | None = None,
    color: str = ACCENT_BLUE,
    height: float = 0.54,
    font_size: int = 20,
    is_hindi: bool = False,
) -> VGroup:
    """Creates a compact pill badge with optional Lucide icon."""
    txt_fn = txt_hi if is_hindi else txt_en
    txt = txt_fn(label, size=font_size, color=color, weight=BOLD)

    elems: list[VMobject] = []
    if icon_name:
        ico = load_icon(icon_name, height=height * 0.52, color=color)
        elems.append(ico)
    elems.append(txt)

    content = VGroup(*elems).arrange(RIGHT, buff=0.14)
    bg = RoundedRectangle(
        corner_radius=height / 2,
        width=content.width + 0.40,
        height=height,
        stroke_color=color,
        stroke_width=1.4,
        fill_color=CARD,
        fill_opacity=0.92,
    )
    content.move_to(bg.get_center())
    return VGroup(bg, content)


def metric_hud(
    label: str,
    value: str,
    icon_name: str | None = None,
    width: float = 3.2,
    height: float = 0.95,
    accent_color: str = ACCENT_AMBER,
) -> VGroup:
    """Displays a key metric HUD card (e.g., Rotations, Orbit %)."""
    box = card(width=width, height=height, stroke=BORDER, fill=CARD)

    top_row: list[VMobject] = []
    if icon_name:
        top_row.append(load_icon(icon_name, height=0.28, color=accent_color))
    top_row.append(txt_en(label.upper(), size=14, color=TEXT_MUTED, weight=BOLD))
    header = VGroup(*top_row).arrange(RIGHT, buff=0.10)

    val = txt_en(value, size=24, color=accent_color, weight=BOLD)
    body = VGroup(header, val).arrange(DOWN, buff=0.08)
    body.move_to(box.get_center())

    res = VGroup(box, body)
    res.value_text = val
    return res


# -------------------------------------------------------------------------
# Specialized Coin & Geometry Builders
# -------------------------------------------------------------------------
def make_coin(
    radius: float = 1.05,
    color: str = ACCENT_AMBER,
    fill_color: str = "#18140c",
    label: str | None = None,
    with_ticks: bool = True,
    with_arrow: bool = True,
    arrow_color: str = ACCENT_RED,
) -> VGroup:
    """
    Constructs an unmistakably rotatable coin with rim ticks, inner groove,
    optional center label, and an anchored witness arrow.
    """
    outer_rim = Circle(
        radius=radius,
        stroke_color=color,
        stroke_width=3.6,
        fill_color=fill_color,
        fill_opacity=0.96,
    )
    inner_groove = Circle(
        radius=radius * 0.82,
        stroke_color=color,
        stroke_width=1.2,
        stroke_opacity=0.45,
    )

    group_parts: list[VMobject] = [outer_rim, inner_groove]

    if with_ticks:
        ticks = VGroup()
        for i in range(12):
            angle = i * (TAU / 12)
            u_dir = np.array([np.cos(angle), np.sin(angle), 0.0])
            tick = Line(
                radius * 0.84 * u_dir,
                radius * 0.96 * u_dir,
                stroke_color=color,
                stroke_width=2.0,
            )
            ticks.add(tick)
        group_parts.append(ticks)

    arrow_mob: Arrow | None = None
    if with_arrow:
        arrow_mob = Arrow(
            start=ORIGIN,
            end=UP * (radius * 0.72),
            buff=0,
            color=arrow_color,
            stroke_width=4.2,
            max_tip_length_to_length_ratio=0.32,
        )
        group_parts.append(arrow_mob)

    if label:
        lbl = txt_en(label, size=int(26 * (radius / 1.05)), color=color, weight=BOLD)
        lbl.move_to(ORIGIN)
        if with_arrow:
            lbl.shift(DOWN * (radius * 0.35))
        group_parts.append(lbl)

    coin = VGroup(*group_parts)
    coin.radius = radius
    coin.arrow = arrow_mob
    return coin
