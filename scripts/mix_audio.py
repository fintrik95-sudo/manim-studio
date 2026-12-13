#!/usr/bin/env python3
"""Mux voiceover WAV and optional UI SFX cues onto a rendered Manim MP4 using ffmpeg."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Mix voiceover + SFX cues onto Manim video")
    parser.add_argument("--video", required=True, help="Input Manim MP4")
    parser.add_argument("--voiceover", required=True, help="Input voiceover WAV")
    parser.add_argument("--sfx-cues", default="", help="Optional JSON file of SFX cues")
    parser.add_argument("--sfx-dir", default="assets/sfx", help="Directory containing SFX WAVs")
    parser.add_argument("--out", required=True, help="Output MP4 path")
    args = parser.parse_args()

    video_path = Path(args.video)
    voice_path = Path(args.voiceover)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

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

    cmd = ["ffmpeg", "-y", "-i", str(video_path), "-i", str(voice_path)]

    if not valid_cues:
        cmd += [
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(out_path),
        ]
    else:
        for cue in valid_cues:
            cmd += ["-i", cue["path"]]

        filter_parts = ["[1:a]volume=1.0[vo]"]
        mix_labels = ["[vo]"]
        for i, cue in enumerate(valid_cues, start=2):
            label = f"[s{i}]"
            delay = cue["time_ms"]
            vol = cue["volume"]
            filter_parts.append(f"[{i}:a]volume={vol:.2f},adelay={delay}|{delay}{label}")
            mix_labels.append(label)

        mix_inputs = "".join(mix_labels)
        filter_parts.append(
            f"{mix_inputs}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0:normalize=0[aout]"
        )

        cmd += [
            "-filter_complex", ";".join(filter_parts),
            "-map", "0:v:0",
            "-map", "[aout]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            str(out_path),
        ]

    print("[info] Running ffmpeg:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"[done] Created {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
