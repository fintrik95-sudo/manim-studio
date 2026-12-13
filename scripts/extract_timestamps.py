#!/usr/bin/env python3
"""Extract exact word- and segment-level timestamps from voiceover using faster-whisper."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from faster_whisper import WhisperModel


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract timestamps with faster-whisper")
    parser.add_argument("--audio", required=True, help="Path to voiceover.wav")
    parser.add_argument("--out", required=True, help="Path to output timestamps.json")
    parser.add_argument("--model", default="medium", help="Whisper model size (small/medium/large-v3)")
    parser.add_argument("--language", default="hi", help="Language code (default: hi)")
    args = parser.parse_args()

    audio_path = Path(args.audio)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    print(f"[info] Loading faster-whisper model '{args.model}' (cpu, int8)...")
    model = WhisperModel(args.model, device="cpu", compute_type="int8")

    print(f"[info] Transcribing {audio_path} with word_timestamps=True...")
    segments_gen, info = model.transcribe(
        str(audio_path),
        language=args.language,
        word_timestamps=True,
        vad_filter=True,
    )

    segments = []
    flat_words = []

    for idx, seg in enumerate(segments_gen):
        seg_words = []
        for w in (seg.words or []):
            word_obj = {
                "word": w.word.strip(),
                "start": round(float(w.start), 3),
                "end": round(float(w.end), 3),
                "probability": round(float(w.probability), 3),
            }
            seg_words.append(word_obj)
            flat_words.append(word_obj)

        segments.append({
            "id": idx + 1,
            "start": round(float(seg.start), 3),
            "end": round(float(seg.end), 3),
            "text": seg.text.strip(),
            "words": seg_words,
        })

    result = {
        "language": info.language,
        "language_probability": round(float(info.language_probability), 3),
        "duration": round(float(info.duration), 3),
        "model": args.model,
        "segment_count": len(segments),
        "word_count": len(flat_words),
        "segments": segments,
        "words": flat_words,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[done] Saved {out_path} — {len(segments)} segments, {len(flat_words)} words, {info.duration:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
