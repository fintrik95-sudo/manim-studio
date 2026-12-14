#!/usr/bin/env python3
"""Autonomous Gemini 4 Hydrogen agent that plans, writes, audits, and auto-fixes ManimCE videos.

Reads project rules (AGENTS.md, DATA_RULE.md), skills (skills/manim-composer,
skills/manimce-best-practices), available assets (icons, sfx, fonts), and Whisper
timestamps.json, then orchestrates Gemini 4 Hydrogen (High Thinking) to produce a
verified ManimCE scene bundle and sfx_cues.json without any manual coding.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

FORBIDDEN_CODE_PATTERNS: list[tuple[str, str]] = [
    (r"\bfrom\s+manimlib\b|\bimport\s+manimlib\b", "ManimGL import 'manimlib' is invalid; use 'from manim import *'."),
    (r"\bShowCreation\b", "Deprecated 'ShowCreation'; use 'Create' in ManimCE."),
    (r"\bTextMobject\b|\bTexMobject\b", "Deprecated 'TextMobject'/'TexMobject'; use 'Text' or 'Tex'/'MathTex'."),
    (r"\bFadeInFrom\b|\bFadeOutAndShift\b", "Deprecated FadeInFrom/FadeOutAndShift; use FadeIn(..., shift=...) / FadeOut(..., shift=...)."),
    (r"\.get_graph\s*\(", "Deprecated '.get_graph()'; use 'axes.plot(...)' in ManimCE."),
    (r"\bCONFIG\s*=\s*\{", "ManimGL 'CONFIG' dict pattern is unsupported in ManimCE."),
    (r"\bcamera\.frame\b", "'camera.frame' only works in MovingCameraScene, not standard Scene."),
]

CORE_RULE_FILES = [
    "scenes.md",
    "mobjects.md",
    "animations.md",
    "creation-animations.md",
    "transform-animations.md",
    "animation-groups.md",
    "text.md",
    "text-animations.md",
    "positioning.md",
    "grouping.md",
    "axes.md",
    "graphing.md",
    "shapes.md",
    "lines.md",
    "colors.md",
    "styling.md",
    "timing.md",
    "updaters.md",
    "camera.md",
    "latex.md",
]


def find_repo_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "assets").is_dir() and (p / "skills").is_dir():
            return p
    return Path.cwd()


def read_text_safe(path: Path, max_chars: int = 12000) -> str:
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) > max_chars:
        return text[:max_chars] + "\n...[truncated]..."
    return text


def get_audio_duration(audio_path: Path) -> float:
    """Return audio duration in seconds for WAV (wave) or MP3/other (ffprobe)."""
    if audio_path.suffix.lower() == ".wav":
        with wave.open(str(audio_path), "rb") as w:
            return w.getnframes() / float(w.getframerate())
    ffprobe_bin = shutil.which("ffprobe")
    if ffprobe_bin:
        res = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and res.stdout.strip():
            return float(res.stdout.strip())
    return 0.0


def read_brief_text(brief_path: Path, max_chars: int = 20000) -> str:
    """Read episode brief from .docx, .md, or .txt."""
    if not brief_path.is_file():
        return ""
    if brief_path.suffix.lower() == ".docx":
        with zipfile.ZipFile(brief_path) as zf:
            xml_bytes = zf.read("word/document.xml")
        root = ET.fromstring(xml_bytes)
        paragraphs = []
        for p in root.iter():
            if p.tag.endswith("}p"):
                text = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                if text.strip():
                    paragraphs.append(text.strip())
        content = "\n".join(paragraphs)
    else:
        content = brief_path.read_text(encoding="utf-8", errors="replace")
    if len(content) > max_chars:
        return content[:max_chars] + "\n...[truncated]..."
    return content


def extract_code_or_json(raw: str, expect: str = "json") -> str:
    """Strip markdown fences cleanly and extract JSON or Python payload."""
    text = raw.strip()

    if expect == "json":
        try:
            json.loads(text)
            return text
        except json.JSONDecodeError:
            pass

        # Strip outermost markdown fence if present
        outer = re.match(r"^```(?:json)?\s*\n(.*)\n```\s*$", text, re.DOTALL | re.IGNORECASE)
        if outer:
            candidate = outer.group(1).strip()
            try:
                json.loads(candidate)
                return candidate
            except json.JSONDecodeError:
                text = candidate

        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            candidate = text[first_brace : last_brace + 1]
            json.loads(candidate)
            return candidate
        raise ValueError("Response did not contain valid JSON.")

    fence_pattern = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
    matches = fence_pattern.findall(text)
    if matches:
        return max(matches, key=len).strip()
    return text


class GeminiClient:
    """Rate-limit-aware Gemini REST client with thinkingConfig and fallback support."""

    def __init__(
        self,
        api_key: str,
        models: list[str],
        thinking_level: str = "high",
        inter_call_delay: float = 300.0,
        error_fix_delay: float = 60.0,
        max_model_attempts: int = 2,
    ) -> None:
        self.api_key = api_key
        self.models = models
        self.thinking_level = thinking_level
        self.inter_call_delay = inter_call_delay
        self.error_fix_delay = error_fix_delay
        self.max_model_attempts = max(1, max_model_attempts)
        self.last_call_end_ts = 0.0
        self.call_count = 0
        self.history_log: list[dict[str, Any]] = []

    def _wait_rate_limit(self, min_delay: float | None = None) -> None:
        delay = self.inter_call_delay if min_delay is None else min_delay
        if self.last_call_end_ts > 0 and delay > 0:
            elapsed = time.monotonic() - self.last_call_end_ts
            remaining = delay - elapsed
            if remaining > 0:
                print(
                    f"[rate] Waiting {remaining:.1f}s after previous request finished...",
                    flush=True,
                )
                time.sleep(remaining)

    def generate(
        self,
        purpose: str,
        system_prompt: str,
        user_prompt: str,
        expect: str = "text",
        max_output_tokens: int = 65536,
        is_error_recovery: bool = False,
    ) -> str:
        last_error: Exception | None = None

        for model_idx, model in enumerate(self.models):
            current_thinking = self.thinking_level.lower()
            if current_thinking == "xhigh" and "hydrogen" not in model.lower():
                current_thinking = "high"
            use_thinking = current_thinking in ("low", "medium", "high", "xhigh")
            for attempt in range(1, self.max_model_attempts + 1):
                # Normal calls wait inter_call_delay after previous call finished.
                # Error recovery and fallback retries already waited error_fix_delay after the error.
                if model_idx == 0 and attempt == 1 and not is_error_recovery:
                    self._wait_rate_limit(min_delay=self.inter_call_delay)
                self.call_count += 1

                gen_cfg: dict[str, Any] = {
                    "maxOutputTokens": max_output_tokens,
                    "temperature": 0.4,
                }
                if use_thinking:
                    gen_cfg["thinkingConfig"] = {"thinkingLevel": current_thinking}

                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": gen_cfg,
                }

                url = f"{API_BASE}/{model}:generateContent?key={self.api_key}"
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )

                t0 = time.monotonic()
                try:
                    print(
                        f"[api #{self.call_count}] {purpose} -> model={model} "
                        f"(thinking={current_thinking if use_thinking else 'default'}, attempt={attempt})",
                        flush=True,
                    )
                    with urllib.request.urlopen(req, timeout=300) as resp:
                        data = json.loads(resp.read().decode("utf-8"))

                    dt = time.monotonic() - t0
                    candidates = data.get("candidates") or []
                    if not candidates:
                        raise RuntimeError(f"Empty candidates from {model}: {data}")

                    cand = candidates[0]
                    finish_reason = cand.get("finishReason", "UNKNOWN")
                    parts = cand.get("content", {}).get("parts") or []
                    # Exclude internal thinking parts (thought=True)
                    text_parts = [
                        p.get("text", "")
                        for p in parts
                        if isinstance(p, dict) and not p.get("thought", False) and p.get("text")
                    ]
                    raw_text = "\n".join(text_parts).strip()
                    if not raw_text:
                        raise RuntimeError(f"No non-thought text returned by {model} (finishReason={finish_reason})")
                    if finish_reason == "MAX_TOKENS":
                        raise RuntimeError(f"Output truncated at MAX_TOKENS on {model} for {purpose}")

                    usage = data.get("usageMetadata") or {}
                    self.history_log.append({
                        "call": self.call_count,
                        "purpose": purpose,
                        "model": model,
                        "elapsed_sec": round(dt, 2),
                        "finish_reason": finish_reason,
                        "usage": usage,
                    })
                    print(
                        f"[api #{self.call_count}] OK in {dt:.1f}s "
                        f"(tokens: prompt={usage.get('promptTokenCount')}, "
                        f"out={usage.get('candidatesTokenCount')}, "
                        f"thoughts={usage.get('thoughtsTokenCount')})",
                        flush=True,
                    )

                    if expect == "json":
                        return extract_code_or_json(raw_text, expect="json")
                    if expect == "python":
                        return extract_code_or_json(raw_text, expect="python")
                    return raw_text

                except urllib.error.HTTPError as exc:
                    body = exc.read().decode("utf-8", errors="replace")[:800]
                    last_error = RuntimeError(f"{model} HTTP {exc.code}: {body}")
                    print(f"[warn] {last_error}", file=sys.stderr, flush=True)
                    if exc.code == 400 and use_thinking and "thinking" in body.lower():
                        if current_thinking == "xhigh":
                            print("[warn] 'xhigh' thinking rejected; falling back to 'high'...", file=sys.stderr, flush=True)
                            current_thinking = "high"
                        else:
                            use_thinking = False
                        print(f"[rate] Waiting {self.error_fix_delay:.0f}s after error before retry...", file=sys.stderr, flush=True)
                        time.sleep(self.error_fix_delay)
                        continue
                    if exc.code in (400, 404):
                        break  # Try next fallback model
                    wait_s = max(self.error_fix_delay, 30 * attempt) if exc.code == 429 else self.error_fix_delay
                    print(f"[rate] Waiting {wait_s:.0f}s after error before retry...", file=sys.stderr, flush=True)
                    time.sleep(wait_s)
                    continue
                except Exception as exc:
                    last_error = exc
                    print(f"[warn] {model} attempt {attempt} failed: {exc}", file=sys.stderr, flush=True)
                    print(f"[rate] Waiting {self.error_fix_delay:.0f}s after error before retry...", file=sys.stderr, flush=True)
                    time.sleep(self.error_fix_delay)
                finally:
                    self.last_call_end_ts = time.monotonic()

        raise RuntimeError(f"All models failed for '{purpose}'. Last error: {last_error}")


def load_project_context(repo_root: Path) -> dict[str, Any]:
    icons = sorted(p.name for p in (repo_root / "assets" / "icons").glob("*.svg"))
    sfx = sorted(p.name for p in (repo_root / "assets" / "sfx").glob("*.wav"))
    fonts = sorted(p.name for p in (repo_root / "assets" / "fonts").glob("*"))

    rules_bundle = []
    for fname in CORE_RULE_FILES:
        content = read_text_safe(repo_root / "skills" / "manimce-best-practices" / "rules" / fname, max_chars=7000)
        if content:
            rules_bundle.append(f"### Rule: {fname}\n{content}")

    composer_refs = []
    for fname in ("narrative-patterns.md", "visual-techniques.md", "scene-examples.md"):
        content = read_text_safe(repo_root / "skills" / "manim-composer" / "references" / fname, max_chars=7000)
        if content:
            composer_refs.append(f"### Composer Reference: {fname}\n{content}")

    return {
        "agents_md": read_text_safe(repo_root / "AGENTS.md", max_chars=8000),
        "data_rule_md": read_text_safe(repo_root / "DATA_RULE.md", max_chars=8000),
        "composer_skill": read_text_safe(repo_root / "skills" / "manim-composer" / "SKILL.md", max_chars=8000),
        "composer_refs": "\n\n".join(composer_refs),
        "manimce_skill": read_text_safe(repo_root / "skills" / "manimce-best-practices" / "SKILL.md", max_chars=8000),
        "manimce_rules": "\n\n".join(rules_bundle),
        "icons": icons,
        "sfx": sfx,
        "fonts": fonts,
    }


def format_segments_summary(ts_data: dict[str, Any]) -> str:
    lines = []
    for seg in ts_data.get("segments", []):
        lines.append(f"[{seg['id']:03d}] {seg['start']:.2f}s -> {seg['end']:.2f}s | {seg['text']}")
    return "\n".join(lines)


def format_window_timestamps(ts_data: dict[str, Any], start_sec: float, end_sec: float) -> str:
    lines = []
    for seg in ts_data.get("segments", []):
        if seg["end"] >= start_sec - 2.0 and seg["start"] <= end_sec + 2.0:
            words_str = " ".join(f"{w['word']}({w['start']:.2f})" for w in seg.get("words", []))
            lines.append(
                f"[{seg['start']:.2f}s - {seg['end']:.2f}s] {seg['text']}\n  words: {words_str}"
            )
    return "\n".join(lines)


def audit_python_file(
    py_file: Path,
    scene_name: str,
    total_duration: float,
    valid_icons: set[str],
) -> list[str]:
    """Static pre-render audit for one generated Python file."""
    errors: list[str] = []
    devanagari_re = re.compile(r"[\u0900-\u097F₹]")
    src = py_file.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(src, filename=py_file.name)
    except SyntaxError as exc:
        return [f"{py_file.name}: SyntaxError line {exc.lineno}: {exc.msg}"]

    for pat, msg in FORBIDDEN_CODE_PATTERNS:
        if re.search(pat, src):
            errors.append(f"{py_file.name}: {msg}")

    has_manim_import = any(
        (isinstance(n, ast.ImportFrom) and n.module == "manim")
        or (isinstance(n, ast.Import) and any(a.name == "manim" for a in n.names))
        for n in tree.body
    )
    if py_file.name in ("common.py", "scene.py") or py_file.name.startswith("part_"):
        if not has_manim_import:
            errors.append(f"{py_file.name}: Missing 'from manim import *' import.")

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value.strip()
            if val.endswith(".svg") and len(val) > 4:
                icon_name = Path(val).name
                if icon_name not in valid_icons:
                    errors.append(
                        f"{py_file.name}: Unknown SVG icon '{val}'. Valid icons: {sorted(valid_icons)}"
                    )

        if isinstance(node, ast.Call):
            func_name = ""
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
            if func_name in ("MathTex", "Tex"):
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        if devanagari_re.search(arg.value):
                            errors.append(
                                f"{py_file.name}: {func_name} contains Hindi/₹ ('{arg.value[:40]}'); "
                                "use Text(..., font='Noto Sans Devanagari') or Text(..., font='Inter') instead."
                            )
            if func_name == "play":
                for arg in node.args:
                    if (
                        isinstance(arg, ast.Call)
                        and isinstance(arg.func, ast.Attribute)
                        and arg.func.attr in ("add", "remove", "clear", "wait")
                    ):
                        errors.append(
                            f"{py_file.name}: Invalid '{arg.func.attr}(...)' call inside play(); call it before play()."
                        )

    if py_file.name == "common.py":
        defined_names = set()
        for n in tree.body:
            if isinstance(n, ast.FunctionDef):
                defined_names.add(n.name)
            elif isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Name):
                        defined_names.add(t.id)
            elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                defined_names.add(n.target.id)
        for req_sym in ("BG", "sync_to", "clear_stage"):
            if req_sym not in defined_names:
                errors.append(f"common.py: Missing required symbol '{req_sym}'")

    if py_file.name.startswith("part_"):
        has_common_import = any(
            isinstance(n, ast.ImportFrom) and n.module == "common"
            for n in tree.body
        )
        if not has_common_import:
            errors.append(f"{py_file.name}: Missing 'from common import *' import.")

        render_fns = [
            n for n in tree.body
            if isinstance(n, ast.FunctionDef) and n.name == "render"
        ]
        if not render_fns:
            errors.append(f"{py_file.name}: Must define top-level function 'def render(scene):'")
        else:
            for node in ast.walk(render_fns[0]):
                if isinstance(node, ast.Name) and node.id == "self":
                    errors.append(f"{py_file.name}: Uses 'self' inside render(scene); use 'scene' instead.")
                    break

        sync_times: list[float] = []
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "sync_to"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, (int, float))
            ):
                t_val = float(node.args[1].value)
                if t_val < 0 or t_val > total_duration + 3.0:
                    errors.append(
                        f"{py_file.name}: sync_to time {t_val:.2f}s out of bounds [0, {total_duration:.2f}s]"
                    )
                if sync_times and t_val < sync_times[-1] - 0.1:
                    errors.append(
                        f"{py_file.name}: Non-monotonic sync_to ({t_val:.2f}s < previous {sync_times[-1]:.2f}s)"
                    )
                sync_times.append(t_val)

    if py_file.name == "scene.py":
        has_scene = any(
            isinstance(n, ast.ClassDef) and n.name == scene_name
            for n in tree.body
        )
        if not has_scene:
            errors.append(f"scene.py: Missing Scene class '{scene_name}'")

    return errors


def audit_generated_bundle(
    bundle_dir: Path,
    scene_name: str,
    total_duration: float,
    valid_icons: set[str],
    valid_sfx: set[str],
) -> list[str]:
    """Static pre-render audit catching syntax, asset, LaTeX, and deprecated Manim issues."""
    errors: list[str] = []

    py_files = sorted(bundle_dir.glob("*.py"))
    if not (bundle_dir / "scene.py").is_file():
        errors.append("Missing required file: scene.py")
    if not (bundle_dir / "common.py").is_file():
        errors.append("Missing required file: common.py")

    part_files = sorted(bundle_dir.glob("part_*.py"))
    if not part_files:
        errors.append("Missing required part_*.py files")

    for py_file in py_files:
        errors.extend(audit_python_file(py_file, scene_name, total_duration, valid_icons))

    # Validate sfx_cues.json
    sfx_path = bundle_dir / "sfx_cues.json"
    if not sfx_path.is_file():
        errors.append("Missing sfx_cues.json")
    else:
        try:
            sfx_data = json.loads(sfx_path.read_text(encoding="utf-8"))
            cues = sfx_data if isinstance(sfx_data, list) else sfx_data.get("cues", [])
            if not isinstance(cues, list):
                errors.append("sfx_cues.json: 'cues' must be a list")
            else:
                for idx, cue in enumerate(cues):
                    if not isinstance(cue, dict):
                        errors.append(f"sfx_cues.json[{idx}]: cue must be an object")
                        continue
                    sfx_name = str(cue.get("sfx", ""))
                    if sfx_name not in valid_sfx:
                        errors.append(f"sfx_cues.json[{idx}]: invalid sfx '{sfx_name}'. Valid: {sorted(valid_sfx)}")
                    t = float(cue.get("time", -1))
                    if t < 0 or t > total_duration + 1.0:
                        errors.append(f"sfx_cues.json[{idx}]: time {t} out of bounds [0, {total_duration:.2f}]")
        except Exception as exc:
            errors.append(f"sfx_cues.json parse error: {exc}")

    return errors


def run_manim_check(bundle_dir: Path, scene_name: str, quality: str = "l") -> tuple[bool, str]:
    """Run Manim low-quality render check across the full scene."""
    verify_media = bundle_dir.parent / f"_verify_media_{bundle_dir.name}"
    shutil.rmtree(verify_media, ignore_errors=True)
    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{bundle_dir}{os.pathsep}{existing_pp}" if existing_pp else str(bundle_dir)

    cmd = [
        "manim",
        f"-q{quality}",
        str(bundle_dir / "scene.py"),
        scene_name,
        "--media_dir",
        str(verify_media),
    ]
    print(f"[verify] Running: {' '.join(cmd)}", flush=True)
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    if proc.returncode != 0:
        tail = "\n".join(combined.splitlines()[-120:])
        shutil.rmtree(verify_media, ignore_errors=True)
        return False, tail

    mp4s = list((verify_media / "videos").rglob(f"{scene_name}.mp4"))
    if not mp4s:
        tail = "\n".join(combined.splitlines()[-60:])
        shutil.rmtree(verify_media, ignore_errors=True)
        return False, "Manim exited 0 but no output MP4 was produced.\n" + tail

    mp4_name = mp4s[0].name
    shutil.rmtree(verify_media, ignore_errors=True)
    return True, mp4_name


def build_scene_wrapper(bundle_dir: Path, scene_name: str, part_count: int, total_duration: float) -> str:
    imports = "\n".join(f"import part_{i}" for i in range(1, part_count + 1))
    calls = "\n".join(f"        part_{i}.render(self)" for i in range(1, part_count + 1))
    return f'''from __future__ import annotations

import sys
from pathlib import Path

_BUNDLE_DIR = str(Path(__file__).resolve().parent)
if _BUNDLE_DIR not in sys.path:
    sys.path.insert(0, _BUNDLE_DIR)

from manim import *
from common import BG, sync_to
{imports}


class {scene_name}(Scene):
    """Autonomous ManimCE scene generated from Whisper timestamps."""

    def construct(self) -> None:
        self.camera.background_color = BG
{calls}
        sync_to(self, {total_duration:.2f})
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="Autonomous Gemini 4 Hydrogen Manim Video Agent")
    parser.add_argument("--timestamps", required=True, help="Path to Whisper timestamps.json")
    parser.add_argument("--audio", required=True, help="Path to voiceover audio file (WAV/MP3)")
    parser.add_argument("--brief", default="", help="Optional path to episode brief (.docx/.md/.txt)")
    parser.add_argument("--out-dir", required=True, help="Directory for generated Manim files")
    parser.add_argument("--scene-name", default="AutoExplainerScene", help="Target Manim Scene class name")
    parser.add_argument("--primary-model", default="gemini-4-hydrogen", help="Primary Gemini model ID")
    parser.add_argument("--fallback-models", default="gemini-3.8-flash,gemini-3.6-flash", help="Comma-separated fallback models")
    parser.add_argument("--fix-models", default="gemini-3.8-flash,gemini-3.6-flash", help="Comma-separated models for error auto-fix")
    parser.add_argument("--thinking-level", default="high", help="Thinking level (low/medium/high/xhigh)")
    parser.add_argument("--fix-thinking-level", default="high", help="Thinking level for error auto-fix")
    parser.add_argument("--inter-call-delay", type=float, default=300.0, help="Seconds after request finishes before next normal call")
    parser.add_argument("--error-fix-delay", type=float, default=60.0, help="Seconds after an error before triggering fix/retry")
    parser.add_argument("--max-fix-attempts", type=int, default=8, help="Max auto-fix attempts on errors")
    parser.add_argument("--quality-check", default="l", help="Manim quality flag for verification check")
    parser.add_argument("--skip-render-check", action="store_true", help="Skip manim -ql execution check")
    parser.add_argument("--plan-only", action="store_true", help="Generate only the scene plan and execution strategy (1 API call), then exit")
    parser.add_argument("--plan-file", default="", help="Optional existing scenes_plan.json to reuse (skips Plan API call)")
    parser.add_argument(
        "--step",
        default="all",
        choices=["all", "common", "part", "finalize", "hydrogen-audit", "fix-render"],
        help="Run full pipeline or a single step (for split jobs with external wait timers)",
    )
    parser.add_argument("--part-index", type=int, default=1, help="1-based part index when --step part is used")
    parser.add_argument("--max-model-attempts", type=int, default=2, help="Max retry attempts per model")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key and args.step != "finalize":
        print("ERROR: GEMINI_API_KEY is missing.", file=sys.stderr)
        return 1

    ts_path = Path(args.timestamps).resolve()
    audio_path = Path(args.audio).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if not ts_path.is_file():
        print(f"ERROR: timestamps.json not found: {ts_path}", file=sys.stderr)
        return 1
    if not audio_path.is_file():
        print(f"ERROR: audio file not found: {audio_path}", file=sys.stderr)
        return 1

    brief_text = ""
    if args.brief:
        brief_path = Path(args.brief).resolve()
        if brief_path.is_file():
            brief_text = read_brief_text(brief_path)
            print(f"[info] Loaded episode brief ({len(brief_text)} chars): {brief_path.name}", flush=True)
        else:
            print(f"[warn] Brief file not found, continuing without brief: {brief_path}", file=sys.stderr, flush=True)

    repo_root = find_repo_root(Path(__file__).resolve().parent)
    ctx = load_project_context(repo_root)
    ts_data = json.loads(ts_path.read_text(encoding="utf-8"))
    audio_dur = get_audio_duration(audio_path)
    ts_dur = float(ts_data.get("duration") or audio_dur)
    total_duration = max(audio_dur, ts_dur)
    print(
        f"[info] Audio duration={audio_dur:.2f}s, timestamps duration={ts_dur:.2f}s, "
        f"segments={len(ts_data.get('segments', []))}, words={ts_data.get('word_count')}",
        flush=True,
    )

    models = [args.primary_model.strip()] + [
        m.strip() for m in args.fallback_models.split(",") if m.strip()
    ]
    fix_models = [m.strip() for m in args.fix_models.split(",") if m.strip()] or models
    client = GeminiClient(
        api_key=api_key,
        models=models,
        thinking_level=args.thinking_level,
        inter_call_delay=args.inter_call_delay,
        error_fix_delay=args.error_fix_delay,
        max_model_attempts=args.max_model_attempts,
    )
    fix_client = GeminiClient(
        api_key=api_key,
        models=fix_models,
        thinking_level=args.fix_thinking_level,
        inter_call_delay=args.inter_call_delay,
        error_fix_delay=args.error_fix_delay,
        max_model_attempts=args.max_model_attempts,
    )

    valid_icons = set(ctx["icons"])
    valid_sfx = set(ctx["sfx"])
    part_count = max(1, min(4, math.ceil(total_duration / 200.0)))

    # ------------------------------------------------------------------
    # STEP 1: Architect / Scene Plan + SFX Cues (Call 1)
    # ------------------------------------------------------------------
    plan_system = (
        "You are an expert educational explainer architect and Manim director.\n"
        "Strictly obey ALL rules in AGENTS.md, DATA_RULE.md, and the manim-composer skill.\n"
        "Output ONLY valid JSON (no prose outside JSON)."
    )
    parts_rule = (
        f"- YOU decide how many contiguous parts (1 or more) to split the {total_duration:.2f}s timeline into (covering 0.0s to {total_duration:.2f}s with NO gaps and NO overlaps), and explain in `execution_strategy` how many API requests you need to generate the complete Manim code (and whether 1 request or multiple requests is safer)."
        if args.plan_only
        else f"- Split the {total_duration:.2f}s timeline cleanly into EXACTLY {part_count} contiguous parts covering 0.0s to {total_duration:.2f}s with NO gaps and NO overlaps."
    )
    strategy_schema = (
        '  "execution_strategy": {\n'
        '    "recommended_parts": 2,\n'
        '    "estimated_code_requests": 3,\n'
        '    "single_request_possible": false,\n'
        '    "reasoning": "Why this step/request count is optimal for quality and zero errors"\n'
        '  },\n'
        if args.plan_only
        else ""
    )
    plan_user = f"""Create a complete scene-by-scene visual plan and SFX cue sheet from this Whisper transcript.

=== AGENTS.md ===
{ctx['agents_md']}

=== DATA_RULE.md ===
{ctx['data_rule_md']}

=== SKILL: manim-composer ===
{ctx['composer_skill']}

{ctx['composer_refs']}

=== AVAILABLE PROJECT ASSETS ===
- Fonts: {ctx['fonts']} (use "Inter" for English/numbers/₹, "Noto Sans Devanagari" for Hindi)
- Valid SVG icons in assets/icons/ (ONLY use filenames from this exact list): {ctx['icons']}
- Valid SFX files in assets/sfx/ (ONLY use filenames from this exact list): {ctx['sfx']}

{f"=== EPISODE MASTER BRIEF ==={chr(10)}{brief_text}{chr(10)}" if brief_text else ""}=== AUDIO TIMELINE ({total_duration:.2f} seconds total) ===
{format_segments_summary(ts_data)}

=== OUTPUT JSON SCHEMA ===
Return ONE JSON object with exact keys:
{{
  "title": "Episode title",
  "total_duration": {total_duration:.2f},
{strategy_schema}  "parts": [
    {{
      "part_number": 1,
      "start_sec": 0.0,
      "end_sec": 220.0,
      "sections": [
        {{
          "id": "sec_01",
          "title": "Short title",
          "start_sec": 0.0,
          "end_sec": 55.0,
          "narration_summary": "What the Hindi voiceover explains here",
          "visual_metaphor": "Concrete 3b1b/fintech visual plan — ZERO captions/subtitles",
          "icons": ["tag.svg"],
          "key_beats": [
            {{"time": 2.5, "action": "Reveal visual element"}},
            {{"time": 12.0, "action": "Animate next visual step"}}
          ]
        }}
      ]
    }}
  ],
  "sfx_cues": [
    {{"sfx": "whoosh.wav", "time": 0.0, "volume": 0.30}}
  ]
}}

Rules:
{parts_rule}
- No element should overlap with any other element.
- ZERO subtitles or verbatim spoken-word captions on screen.
- Every icon in `icons` MUST be from the valid SVG icons list.
- Every sfx in `sfx_cues` MUST be from the valid SFX list, with 0 <= time <= {total_duration:.2f} and volume between 0.18 and 0.40.
"""

    plan: dict[str, Any] = {}
    if args.plan_file:
        plan_src = Path(args.plan_file).resolve()
        if not plan_src.is_file():
            print(f"ERROR: plan-file not found: {plan_src}", file=sys.stderr)
            return 1
        plan = json.loads(plan_src.read_text(encoding="utf-8"))
        print(f"[info] Reusing existing plan: {plan_src}", flush=True)
    elif (out_dir / "scenes_plan.json").is_file() and args.step != "all":
        plan = json.loads((out_dir / "scenes_plan.json").read_text(encoding="utf-8"))
        print(f"[info] Loaded existing scenes_plan.json from {out_dir}", flush=True)
    else:
        for plan_attempt in range(1, 3):
            plan_json_str = client.generate(
                f"Scene Plan + SFX Cues (attempt {plan_attempt})",
                plan_system,
                plan_user,
                expect="json",
            )
            candidate_plan = json.loads(plan_json_str)
            cand_parts = candidate_plan.get("parts") or []
            if (
                isinstance(cand_parts, list)
                and len(cand_parts) >= 1
                and all(isinstance(p, dict) and "start_sec" in p and "end_sec" in p for p in cand_parts)
            ):
                plan = candidate_plan
                break
            print(f"[warn] Plan validation failed on attempt {plan_attempt}, retrying...", file=sys.stderr, flush=True)
        if not plan:
            raise RuntimeError("scenes_plan.json failed validation after retries.")

    if not (out_dir / "scenes_plan.json").is_file() or not args.plan_file:
        (out_dir / "scenes_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

    if not (out_dir / "sfx_cues.json").is_file():
        raw_cues = plan.get("sfx_cues") or []
        clean_cues = [
            {
                "sfx": c["sfx"],
                "time": round(float(c["time"]), 3),
                "volume": round(max(0.05, min(0.8, float(c.get("volume", 0.30)))), 2),
            }
            for c in raw_cues
            if isinstance(c, dict) and c.get("sfx") in valid_sfx and 0 <= float(c.get("time", -1)) <= total_duration
        ]
        (out_dir / "sfx_cues.json").write_text(
            json.dumps({"episode": out_dir.name, "cues": clean_cues}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    parts = plan.get("parts") or []
    if len(parts) != part_count:
        print(f"[info] Adjusting part_count from {part_count} to {len(parts)} per plan", flush=True)
        part_count = len(parts)
    if part_count < 1:
        raise RuntimeError("scenes_plan.json returned 0 parts.")

    def flush_agent_log() -> None:
        log_path = out_dir / "agent_log.json"
        prev_calls: list[dict[str, Any]] = []
        if log_path.is_file():
            try:
                prev_calls = json.loads(log_path.read_text(encoding="utf-8")).get("calls", [])
            except Exception:
                prev_calls = []
        all_calls = prev_calls + client.history_log + fix_client.history_log
        log_path.write_text(
            json.dumps(
                {
                    "total_api_calls": len(all_calls),
                    "models": models,
                    "fix_models": fix_models,
                    "calls": all_calls,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    def run_single_file_fix(target_file: Path, errors_list: list[str]) -> list[str]:
        """Use fix_client (flash) to resolve static errors on one file after error_fix_delay."""
        cur_errs = errors_list
        for round_idx in range(1, args.max_fix_attempts + 1):
            if not cur_errs:
                break
            if args.error_fix_delay > 0:
                print(
                    f"[rate] Error detected in {target_file.name}. Waiting {args.error_fix_delay:.0f}s before auto-fix...",
                    flush=True,
                )
                time.sleep(args.error_fix_delay)
            fix_prompt = f"""Fix the static audit error(s) in `{target_file.name}`.

=== ERRORS ===
{chr(10).join(cur_errs)}

=== VALID SVG ICONS ===
{ctx['icons']}

=== MANIMCE RULES REFERENCE ===
{ctx['manimce_skill']}

=== CURRENT {target_file.name} ===
```python
{target_file.read_text(encoding="utf-8", errors="replace")}
```

Return ONLY a JSON object:
{{
  "files": {{
    "{target_file.name}": "...complete fixed file content..."
  }},
  "explanation": "Brief root-cause summary"
}}
"""
            fix_json = fix_client.generate(
                f"Auto-Fix {target_file.name} (Round {round_idx})",
                "You are a senior ManimCE engineer. Output ONLY valid JSON.",
                fix_prompt,
                expect="json",
                is_error_recovery=True,
            )
            fix_obj = json.loads(fix_json)
            updated = (fix_obj.get("files") or {}).get(target_file.name)
            if updated:
                target_file.write_text(str(updated).rstrip() + "\n", encoding="utf-8")
                print(f"[fix] Updated {target_file.name}: {fix_obj.get('explanation', '')}", flush=True)
            cur_errs = audit_python_file(target_file, args.scene_name, total_duration, valid_icons)
        return cur_errs

    if args.plan_only:
        flush_agent_log()
        print(f"[done] Plan-only mode complete with {client.call_count} API call(s).", flush=True)
        return 0

    # ------------------------------------------------------------------
    # STEP 2: Generate common.py + part_1..part_N (ManimCE Code)
    # ------------------------------------------------------------------
    code_system = (
        "You are a senior Manim Community Edition (ManimCE v0.22+) animation engineer.\n"
        "Strictly follow AGENTS.md, DATA_RULE.md, and manimce-best-practices.\n"
        "Write clean, bug-free Python code that renders at 1080p60 with zero overlapping mobjects and exact timestamp sync.\n"
        "Keep mobject counts modest (<200 objects per section; avoid 1000-dot loops or massive pixel grids) for fast, reliable 1080p60 rendering."
    )

    plan_overview = json.dumps(
        {
            "title": plan.get("title"),
            "total_duration": plan.get("total_duration"),
            "parts": [
                {
                    "part_number": p.get("part_number"),
                    "sections": [
                        {"id": s.get("id"), "title": s.get("title"), "visual_metaphor": s.get("visual_metaphor")}
                        for s in (p.get("sections") or [])
                    ],
                }
                for p in parts
            ],
        },
        ensure_ascii=False,
        indent=2,
    )

    common_prompt = f"""Write ONLY the complete Python file `common.py` for our ManimCE scene bundle.

=== AGENTS.md ===
{ctx['agents_md']}

=== SKILL: manimce-best-practices ===
{ctx['manimce_skill']}

{ctx['manimce_rules']}

=== VALID ASSETS ===
- Fonts: "Inter" (EN/numbers/₹) and "Noto Sans Devanagari" (Hindi)
- Valid SVG icons in assets/icons/: {ctx['icons']}

=== APPROVED SCENE PLAN OVERVIEW ===
{plan_overview}

{f"=== EPISODE MASTER BRIEF (PRIORITIZE ITS COLORS/STYLE IF SPECIFIED) ==={chr(10)}{brief_text}{chr(10)}" if brief_text else ""}Requirements for `common.py`:
1. Start with `from __future__ import annotations`, `from pathlib import Path`, `from manim import *`.
2. Resolve `ASSETS_DIR` dynamically by walking upward from `Path(__file__).resolve()` until `(p / "assets").is_dir()` is found, with `ICONS_DIR = ASSETS_DIR / "icons"`.
3. Define color constants `BG`, `CARD`, `BORDER`, `TEXT_MAIN`, `TEXT_MUTED`, `ACCENT_BLUE`, `ACCENT_GREEN`, `ACCENT_RED`, `ACCENT_AMBER`, `ACCENT_PURPLE` matching the visual style in the plan (or Master Brief if provided).
4. Define `FONT_EN = "Inter"` and `FONT_HI = "Noto Sans Devanagari"`.
5. Define `sync_to(scene: Scene, target_time: float) -> None`: waits `dt = target_time - scene.renderer.time` if `dt > 0.02`.
6. Define `clear_stage(scene: Scene, run_time: float = 0.5) -> None`: recursively clears updaters (`for sub in m.get_family(): sub.clear_updaters()`), fades out visible drawable mobjects (`not isinstance(m, ValueTracker)` and `(len(m.submobjects) > 0 or len(m.points) > 0)`) if any exist, then calls `scene.clear()`.
7. Define `load_icon(filename: str, height: float = 0.55, color: str = ACCENT_BLUE) -> VMobject`: loads `ICONS_DIR / filename` with `SVGMobject(str(path))`, sets `.set_fill(opacity=0)`, `.set_stroke(color=color, width=2.8)`, `.height = height`, with safe fallback `Circle(...)`.
8. Define `txt_en(s: str, size: int = 26, color: str = TEXT_MAIN, weight=NORMAL, max_width: float | None = None) -> Text` and `txt_hi(s: str, size: int = 24, color: str = TEXT_MAIN, weight=NORMAL, max_width: float | None = None) -> Text` (guarding `t.width > 1e-6` before calling `scale_to_fit_width(max_width)`).
9. Define `card(width: float, height: float, stroke: str = BORDER, fill: str = CARD) -> RoundedRectangle` and any helpful reusable badge/header helper.
10. Keep it pure ManimCE (`VMobject`-safe, zero `MathTex`/`Tex` with Hindi or ₹, zero deprecated symbols).
Output ONLY valid Python code for `common.py`.
"""
    if args.step in ("all", "common"):
        common_code = client.generate("Generate common.py", code_system, common_prompt, expect="python")
        common_path = out_dir / "common.py"
        common_path.write_text(common_code + "\n", encoding="utf-8")
        common_errs = audit_python_file(common_path, args.scene_name, total_duration, valid_icons)
        if common_errs and args.step == "common" and args.max_fix_attempts > 0:
            common_errs = run_single_file_fix(common_path, common_errs)
        if common_errs:
            print("[audit] common.py static issues:", file=sys.stderr, flush=True)
            for e in common_errs:
                print(f"  - {e}", file=sys.stderr, flush=True)
            if args.step == "common":
                flush_agent_log()
                return 1
        if args.step == "common":
            flush_agent_log()
            print(f"[done] Step 'common' complete ({client.call_count + fix_client.call_count} API call(s)).", flush=True)
            return 0
    elif args.step in ("part",):
        common_path = out_dir / "common.py"
        if not common_path.is_file():
            print(f"ERROR: common.py not found in {out_dir} for step '{args.step}'", file=sys.stderr)
            return 1
        common_code = common_path.read_text(encoding="utf-8")
    else:
        common_code = (out_dir / "common.py").read_text(encoding="utf-8") if (out_dir / "common.py").is_file() else ""

    def generate_one_part(idx: int) -> None:
        part = parts[idx - 1]
        p_start = float(part["start_sec"])
        p_end = float(part["end_sec"])
        part_prompt = f"""Write ONLY the complete Python file `part_{idx}.py` implementing Part {idx} of {part_count} ({p_start:.2f}s -> {p_end:.2f}s).

=== common.py (IMPORT FROM THIS EXACT MODULE) ===
```python
{common_code}
```

=== FULL SCENE PLAN FOR PART {idx} ===
{json.dumps(part, ensure_ascii=False, indent=2)}

{f"=== EPISODE MASTER BRIEF ==={chr(10)}{brief_text}{chr(10)}" if brief_text else ""}=== EXACT WHISPER TIMESTAMPS FOR PART {idx} ({p_start:.2f}s -> {p_end:.2f}s) ===
{format_window_timestamps(ts_data, p_start, p_end)}

=== VALID SVG ICONS (ONLY USE THESE FILENAMES) ===
{ctx['icons']}

=== STRICT IMPLEMENTATION RULES ===
1. Start the file with `from __future__ import annotations`, `from manim import *`, and `from common import *`.
2. Define `def render(scene: Scene) -> None:` as the single entry point for Part {idx}.
3. Call `scene.play(...)`, `scene.wait(...)`, `sync_to(scene, t)`, `clear_stage(scene)` (never `self.play` — use `scene`!).
4. Make every visual rich, clear, educational, 3b1b quality: smooth kinematics, clear geometry, step-by-step math/logic, arrows, highlights, and Lucide icons.
5. No element should overlap with any other element. Wrap multi-line Hindi strings cleanly with `\\n` and use `max_width` on `txt_en`/`txt_hi` whenever needed.
6. NEVER put Devanagari Hindi or `₹` inside `MathTex()` or `Tex()`. Use `txt_hi()` / `txt_en()` instead.
7. NEVER put `ValueTracker` or other non-`VMobject`s inside `VGroup()`. Keep `always_redraw(...)` returning a non-empty `VMobject`.
8. All `sync_to(scene, t)` timestamps MUST be monotonically increasing within `[{p_start:.2f}, {p_end:.2f}]`.
9. Always end each section and the end of `render(scene)` by calling `clear_stage(scene)` cleanly so nothing remains on screen for the next section/part!
10. ZERO subtitles/captions of spoken audio.

Output ONLY valid Python code for `part_{idx}.py`.
"""
        part_code = client.generate(f"Generate part_{idx}.py", code_system, part_prompt, expect="python")
        part_path = out_dir / f"part_{idx}.py"
        part_path.write_text(part_code + "\n", encoding="utf-8")

    if args.step == "part":
        if args.part_index < 1 or args.part_index > part_count:
            print(f"ERROR: --part-index {args.part_index} out of range [1, {part_count}]", file=sys.stderr)
            return 1
        generate_one_part(args.part_index)
        part_path = out_dir / f"part_{args.part_index}.py"
        part_errs = audit_python_file(part_path, args.scene_name, total_duration, valid_icons)
        if part_errs and args.max_fix_attempts > 0:
            part_errs = run_single_file_fix(part_path, part_errs)
        flush_agent_log()
        if part_errs:
            print(f"[audit] part_{args.part_index}.py static issues:", file=sys.stderr, flush=True)
            for e in part_errs:
                print(f"  - {e}", file=sys.stderr, flush=True)
            return 1
        print(f"[done] Step 'part_{args.part_index}' complete ({client.call_count + fix_client.call_count} API call(s)).", flush=True)
        return 0

    if args.step == "hydrogen-audit":
        bundle_files = {
            p.name: p.read_text(encoding="utf-8", errors="replace")
            for p in sorted(out_dir.glob("*.py"))
            if p.name != "scene.py"
        }
        files_block = "\n\n".join(
            f"=== FILE: {name} ===\n```python\n{content}\n```"
            for name, content in bundle_files.items()
        )
        audit_prompt = f"""Perform a final holistic quality, visual polish, and overlap audit of our generated ManimCE code against the approved scene plan.

=== APPROVED SCENE PLAN ===
{json.dumps(plan, ensure_ascii=False, indent=2)}

=== GENERATED CODE ===
{files_block}

Check carefully:
1. No element should overlap with any other element.
2. Check if any visual looks weak, plain, cramped, or misaligned with the narration/plan — if something can look noticeably cleaner and better, improve it.
3. Check for any subtle runtime risks (empty strings scaled, missing imports, ValueTracker inside VGroup, non-monotonic sync_to, leftover mobjects not cleared by clear_stage).

If everything is already great, return `{{"files": {{}}, "explanation": "No changes needed"}}`.
If improvements are needed, return ONLY a JSON object mapping ONLY modified filename(s) to their COMPLETE improved Python file contents:
{{
  "files": {{
    "part_2.py": "...complete improved file content..."
  }},
  "explanation": "Brief summary of visual/quality improvements"
}}
"""
        hydrogen_only = GeminiClient(
            api_key=api_key,
            models=[args.primary_model.strip()],
            thinking_level=args.thinking_level,
            inter_call_delay=0.0,
            error_fix_delay=0.0,
            max_model_attempts=1,
        )
        try:
            audit_json = hydrogen_only.generate(
                "Final Hydrogen Quality & Overlap Audit",
                code_system + "\nOutput ONLY valid JSON.",
                audit_prompt,
                expect="json",
            )
            audit_obj = json.loads(audit_json)
            for fname, content in (audit_obj.get("files") or {}).items():
                safe_name = Path(fname).name
                if safe_name in bundle_files:
                    target = out_dir / safe_name
                    backup = target.read_text(encoding="utf-8", errors="replace")
                    target.write_text(str(content).rstrip() + "\n", encoding="utf-8")
                    errs = audit_python_file(target, args.scene_name, total_duration, valid_icons)
                    if errs:
                        print(f"[warn] Reverting Hydrogen audit edit to {safe_name} due to static issues: {errs}", file=sys.stderr, flush=True)
                        target.write_text(backup, encoding="utf-8")
                    else:
                        print(f"[audit] Improved {safe_name}: {audit_obj.get('explanation', '')}", flush=True)
            client.history_log.extend(hydrogen_only.history_log)
            flush_agent_log()
        except Exception as exc:
            print(f"[info] Skipping optional Hydrogen audit (unavailable/quota exhausted): {exc}", flush=True)
        return 0

    if args.step == "all":
        for idx in range(1, part_count + 1):
            generate_one_part(idx)

    # Write scene.py wrapper (if not fix-render)
    if args.step != "fix-render":
        scene_code = build_scene_wrapper(out_dir, args.scene_name, part_count, total_duration)
        (out_dir / "scene.py").write_text(scene_code, encoding="utf-8")

    if args.step == "finalize":
        audit_errors = audit_generated_bundle(
            out_dir, args.scene_name, total_duration, valid_icons, valid_sfx
        )
        if audit_errors:
            print(f"[audit] Found {len(audit_errors)} static issue(s):", file=sys.stderr, flush=True)
            for err in audit_errors:
                print(f"  - {err}", file=sys.stderr, flush=True)
            return 1
        print("[done] Finalize static bundle audit passed.", flush=True)
        return 0

    # ------------------------------------------------------------------
    # STEP 3 & 4: Pre-Render Audit + Manim Check + Auto-Fix Loop (fix_client)
    # ------------------------------------------------------------------
    check_quality = args.quality_check
    for fix_round in range(0, args.max_fix_attempts + 1):
        audit_errors = audit_generated_bundle(
            out_dir, args.scene_name, total_duration, valid_icons, valid_sfx
        )
        if audit_errors:
            print(f"[audit] Found {len(audit_errors)} static issue(s):", file=sys.stderr, flush=True)
            for err in audit_errors:
                print(f"  - {err}", file=sys.stderr, flush=True)
            failure_kind = "STATIC_AUDIT"
            failure_details = "\n".join(audit_errors)
        elif args.skip_render_check:
            print("[done] Static audit passed (skip-render-check enabled).", flush=True)
            break
        else:
            ok, verify_out = run_manim_check(out_dir, args.scene_name, quality=check_quality)
            if ok:
                print(f"[done] Verification render passed: {verify_out}", flush=True)
                break
            print(f"[verify] Manim -q{check_quality} failed:\n{verify_out}", file=sys.stderr, flush=True)
            failure_kind = "MANIM_RUNTIME"
            failure_details = verify_out

        if fix_round >= args.max_fix_attempts:
            print(
                f"ERROR: Exhausted max auto-fix attempts ({args.max_fix_attempts}).",
                file=sys.stderr,
                flush=True,
            )
            flush_agent_log()
            return 1

        if args.error_fix_delay > 0:
            print(
                f"[rate] Error detected ({failure_kind}). Waiting {args.error_fix_delay:.0f}s before auto-fix...",
                flush=True,
            )
            time.sleep(args.error_fix_delay)

        # Identify relevant files currently on disk and ask fix_client (flash) to fix
        bundle_files = {
            p.name: p.read_text(encoding="utf-8", errors="replace")
            for p in sorted(out_dir.glob("*.py")) + ([out_dir / "sfx_cues.json"] if (out_dir / "sfx_cues.json").is_file() else [])
        }
        files_block = "\n\n".join(
            f"=== FILE: {name} ===\n```python\n{content}\n```" if name.endswith(".py")
            else f"=== FILE: {name} ===\n```json\n{content}\n```"
            for name, content in bundle_files.items()
        )

        fix_prompt = f"""Fix the {failure_kind} failure(s) in our ManimCE bundle.

=== FAILURE TRACEBACK / ERRORS ===
{failure_details}

=== VALID SVG ICONS ===
{ctx['icons']}

=== VALID SFX FILES ===
{ctx['sfx']}

=== MANIMCE RULES REFERENCE ===
{ctx['manimce_skill']}

=== CURRENT FILES ===
{files_block}

Return ONLY a JSON object mapping ONLY the modified filename(s) to their COMPLETE fixed file contents:
{{
  "files": {{
    "part_2.py": "...complete fixed file content..."
  }},
  "explanation": "Brief root-cause summary"
}}

Important:
- Return the ENTIRE file content for any file you modify (never partial diffs).
- Preserve all working `sync_to` timestamps and visual quality.
- Never alter `scene.py` class name `{args.scene_name}`.
"""
        fix_json = fix_client.generate(
            f"Auto-Fix Round {fix_round + 1}",
            code_system + "\nOutput ONLY valid JSON.",
            fix_prompt,
            expect="json",
            is_error_recovery=True,
        )
        fix_obj = json.loads(fix_json)
        updated_files = fix_obj.get("files") or {}
        if not updated_files:
            print("[warn] Auto-fix returned empty files dict.", file=sys.stderr, flush=True)
            continue

        for fname, content in updated_files.items():
            safe_name = Path(fname).name
            if safe_name in bundle_files or safe_name.endswith((".py", ".json")):
                (out_dir / safe_name).write_text(str(content).rstrip() + "\n", encoding="utf-8")
                print(f"[fix] Updated {safe_name}: {fix_obj.get('explanation', '')}", flush=True)

    flush_agent_log()
    print(f"[summary] Completed with {client.call_count + fix_client.call_count} total Gemini API calls.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
