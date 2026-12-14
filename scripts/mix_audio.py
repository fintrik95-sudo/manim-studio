#!/usr/bin/env python3
"""Mux voiceover WAV and optional UI SFX cues onto a rendered Manim MP4 using ffmpeg."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


def find_ffmpeg() -> str:
    """Resolve system ffmpeg executable, falling back to imageio-ffmpeg if available."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin:
        return ffmpeg_bin
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise FileNotFoundError(
            "ffmpeg executable not found in PATH and imageio-ffmpeg is unavailable."
        ) from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Mix voiceover + SFX cues onto Manim video")
    parser.add_argument("--video", required=True, help="Input Manim MP4")
    parser.add_argument("--voiceover", required=True, help="Input voiceover WAV/MP3")
    parser.add_argument("--sfx-cues", default="", help="Optional JSON file of SFX cues")
    parser.add_argument("--sfx-dir", default="assets/sfx", help="Directory containing SFX WAVs")
    parser.add_argument("--bgm", default="", help="Optional background music file (MP3/WAV)")
    parser.add_argument("--bgm-volume", type=float, default=0.10, help="BGM volume relative to voiceover")
    parser.add_argument("--out", required=True, help="Output MP4 path")
    args = parser.parse_args()

    video_path = Path(args.video)
    voice_path = Path(args.voiceover)
    out_path = Path(args.out)
    if not video_path.is_file():
        raise FileNotFoundError(f"Input video not found: {video_path}")
    if not voice_path.is_file():
        raise FileNotFoundError(f"Input voiceover not found: {voice_path}")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg_bin = find_ffmpeg()

    cues = []
    if args.sfx_cues and Path(args.sfx_cues).is_file():
        data = json.loads(Path(args.sfx_cues).read_text(encoding="utf-8"))
        cues = data if isinstance(data, list) else data.get("cues", [])

    # Filter to valid SFX files
    sfx_dir = Path(args.sfx_dir)
    valid_cues = []
    for cue in cues:
        sfx_file = sfx_dir / cue["sfx"]
        if sfx_file.is_file():
            valid_cues.append({
                "path": str(sfx_file),
                "time_ms": max(0, int(round(float(cue["time"]) * 1000))),
                "volume": float(cue.get("volume", 0.35)),
            })

    bgm_path = Path(args.bgm) if args.bgm else None
    has_bgm = bgm_path is not None and bgm_path.is_file()

    cmd = [ffmpeg_bin, "-y", "-i", str(video_path), "-i", str(voice_path)]

    if not valid_cues and not has_bgm:
        cmd += [
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            str(out_path),
        ]
    else:
        next_idx = 2
        filter_parts = ["[1:a]aresample=44100,volume=1.0[vo]"]
        mix_labels = ["[vo]"]

        if has_bgm:
            cmd += ["-stream_loop", "-1", "-i", str(bgm_path)]
            bgm_vol = max(0.01, min(1.0, float(args.bgm_volume)))
            filter_parts.append(f"[{next_idx}:a]aresample=44100,volume={bgm_vol:.2f}[bgm]")
            mix_labels.append("[bgm]")
            next_idx += 1

        for cue in valid_cues:
            cmd += ["-i", cue["path"]]
            label = f"[s{next_idx}]"
            delay = cue["time_ms"]
            vol = cue["volume"]
            delay_filter = f",adelay={delay}:all=1" if delay > 0 else ""
            filter_parts.append(f"[{next_idx}:a]aresample=44100,volume={vol:.2f}{delay_filter}{label}")
            mix_labels.append(label)
            next_idx += 1

        mix_inputs = "".join(mix_labels)
        filter_parts.append(
            f"{mix_inputs}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0[aout]"
        )

        cmd += [
            "-filter_complex", ";".join(filter_parts),
            "-map", "0:v:0",
            "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            str(out_path),
        ]

    print("[info] Running ffmpeg:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"[done] Created {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
