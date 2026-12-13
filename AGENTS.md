# Project Rules for Manim Studio (`AGENTS.md`)

## 1. Execution & Scope Rules
- Follow the user's explicit request strictly; do not perform unrequested extra edits, renders, or long waits.
- When triggering GitHub Actions workflows, trigger and return immediately unless explicitly told to wait.

## 2. Language, Content & Data Rules
- Always follow [DATA_RULE.md](DATA_RULE.md):
  - Everyday Hindi narration; **zero captions/subtitles on the video**.
  - Illustrate math/logic with clean hypothetical round numbers clearly labeled as examples ("मान लीजिए / Suppose").
  - Educational explanations only; no personalized financial advice, no live market/bank data, no unverified statistics.

## 3. Mandatory Skills & Planning Workflow
1. **Plan First (`manim-composer`):** Before writing Manim Python code, read `skills/manim-composer/SKILL.md` and break the entire audio timeline from `timestamps.json` into clear visual scenes with exact start/end times, visual metaphors, icons, and pacing.
2. **Implement with ManimCE (`manimce-best-practices`):** Read `skills/manimce-best-practices/SKILL.md` and relevant `skills/manimce-best-practices/rules/*.md`. Always use Manim Community Edition (`from manim import *`), never `manimlib`.

## 4. Visual, Typography & Sync Standards
- **Frame Safety:** 16:9 canvas is `14.22 x 8.0` (`x` in `[-7.1, 7.1]`, `y` in `[-4.0, 4.0]`). Keep all content comfortably inside safe margins (`|x| <= 6.2`, `|y| <= 3.3`) with zero overlap or clipping.
- **Fonts:** Use `"Inter"` for English text, numbers, percentages, and `₹` amounts; use `"Noto Sans Devanagari"` for Devanagari Hindi text.
- **LaTeX Safety:** Never pass Devanagari characters or `₹` to `Tex()` or `MathTex()`. Use `Text(...)` for Hindi/rupee text and `MathTex(...)` only for pure ASCII mathematical notation.
- **Project Assets Only:**
  - Only load SVG icons that actually exist in `assets/icons/` (style Lucide stroke icons with `.set_fill(opacity=0)` and `.set_stroke(...)`).
  - Only reference sound effects that actually exist in `assets/sfx/` (`alert.wav`, `ding.wav`, `pop.wav`, `tick.wav`, `whoosh.wav`).
- **Audio Sync & Cleanup:**
  - Sync beats to Whisper `timestamps.json` using monotonic `sync_to(target_time)`.
  - Clear/fade out previous scene mobjects cleanly before starting the next section so visuals never collide.
