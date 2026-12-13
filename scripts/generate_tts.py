#!/usr/bin/env python3
"""Generate Hindi voiceover WAV in clean chunks using Gemini TTS API.

Uses Python stdlib only (no extra SDK dependency). Reads GEMINI_API_KEY from env.
Automatically retries on rate limits (429) and falls back across TTS models.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

DEFAULT_MODELS = [
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts",
    "gemini-2.5-flash-preview-tts",
]

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def parse_sample_rate(mime_type: str, default: int = 24000) -> int:
    match = re.search(r"rate=(\d+)", mime_type or "")
    return int(match.group(1)) if match else default


def call_gemini_tts(
    api_key: str,
    model: str,
    text: str,
    voice_name: str,
    style_prompt: str = "",
    timeout: int = 120,
) -> tuple[bytes, int]:
    """Return (pcm_bytes, sample_rate) from Gemini TTS generateContent."""
    url = f"{API_BASE}/{model}:generateContent?key={api_key}"
    prompt_text = f"{style_prompt.strip()}\n\n{text.strip()}" if style_prompt.strip() else text.strip()

    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {"voiceName": voice_name}
                }
            },
        },
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Empty candidates from {model}: {data}")

    parts = candidates[0].get("content", {}).get("parts") or []
    for part in parts:
        inline = part.get("inlineData") or part.get("inline_data")
        if inline and inline.get("data"):
            mime = inline.get("mimeType") or inline.get("mime_type") or "audio/L16;rate=24000"
            raw = base64.b64decode(inline["data"])
            sample_rate = parse_sample_rate(mime, default=24000)
            # If the API returned a full WAV container, strip the 44-byte RIFF header
            if raw[:4] == b"RIFF" and len(raw) > 44:
                raw = raw[44:]
            return raw, sample_rate

    raise RuntimeError(f"No audio inlineData returned from {model}: {data}")


def synthesize_chunk(
    api_key: str,
    models: list[str],
    text: str,
    voice_name: str,
    style_prompt: str,
    max_retries: int = 2,
) -> tuple[bytes, int, str]:
    last_err: Exception | None = None
    for model in models:
        for attempt in range(1, max_retries + 1):
            try:
                pcm, sr = call_gemini_tts(
                    api_key=api_key,
                    model=model,
                    text=text,
                    voice_name=voice_name,
                    style_prompt=style_prompt,
                )
                return pcm, sr, model
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")[:400]
                last_err = RuntimeError(f"{model} HTTP {exc.code}: {body}")
                print(f"[warn] {last_err}", file=sys.stderr)
                if exc.code in (400, 404):
                    break  # Move to next model immediately
                if exc.code == 429 and attempt < max_retries:
                    wait_s = 22 * attempt
                    print(f"[info] Rate limited on {model}, waiting {wait_s}s...", file=sys.stderr)
                    time.sleep(wait_s)
                    continue
                if exc.code >= 500 and attempt < max_retries:
                    time.sleep(5 * attempt)
                    continue
                break
            except Exception as exc:
                last_err = exc
                print(f"[warn] {model} attempt {attempt} failed: {exc}", file=sys.stderr)
                if attempt < max_retries:
                    time.sleep(4 * attempt)
    raise RuntimeError(f"All TTS models failed. Last error: {last_err}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate chunked Hindi voiceover with Gemini TTS")
    parser.add_argument("--script", required=True, help="Path to script.json")
    parser.add_argument("--out-dir", required=True, help="Output directory for voiceover.wav")
    parser.add_argument("--voice", default="Charon", help="Gemini TTS prebuilt voice name")
    parser.add_argument("--models", default="", help="Comma-separated model fallback list")
    parser.add_argument("--inter-call-delay", type=float, default=22.0, help="Seconds between chunk calls to respect 3 RPM free tier")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is missing.", file=sys.stderr)
        return 1

    script_path = Path(args.script)
    script = json.loads(script_path.read_text(encoding="utf-8"))

    # Default to a single TTS request for the entire script to preserve daily RPD quota.
    if isinstance(script.get("text"), str) and script["text"].strip():
        chunks = [{"id": "full", "section": "full", "pause_after_ms": 200, "text": script["text"].strip()}]
    else:
        raw_chunks = script.get("chunks") or []
        if not raw_chunks:
            print("ERROR: script.json has neither 'text' nor 'chunks'.", file=sys.stderr)
            return 1
        combined = " ".join(c["text"].strip() for c in raw_chunks if c.get("text", "").strip())
        chunks = [{"id": "full", "section": "full", "pause_after_ms": 200, "text": combined}]

    # Keep style prompt empty by default so TTS never speaks stage directions aloud.
    style_prompt = ""
    models = [m.strip() for m in args.models.split(",") if m.strip()] or list(DEFAULT_MODELS)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    voiceover_path = out_dir / "voiceover.wav"
    meta_path = out_dir / "chunk_meta.json"

    all_pcm = bytearray()
    sample_rate = 24000
    cursor_sec = 0.0
    meta_chunks = []

    for idx, chunk in enumerate(chunks):
        chunk_id = chunk.get("id", f"chunk_{idx+1:02d}")
        section = chunk.get("section", chunk_id)
        text = chunk["text"].strip()
        pause_ms = int(chunk.get("pause_after_ms", 450))

        if idx > 0 and args.inter_call_delay > 0:
            print(f"[info] Waiting {args.inter_call_delay:.1f}s before next TTS call...")
            time.sleep(args.inter_call_delay)

        print(f"[info] Generating {chunk_id} ({section}) — {len(text)} chars...")
        pcm, sr, used_model = synthesize_chunk(
            api_key=api_key,
            models=models,
            text=text,
            voice_name=args.voice,
            style_prompt=style_prompt,
        )
        if idx == 0:
            sample_rate = sr
        elif sr != sample_rate:
            print(f"[warn] Sample rate changed ({sample_rate} -> {sr}) on {chunk_id}", file=sys.stderr)

        duration_sec = len(pcm) / (2 * sample_rate)
        start_sec = cursor_sec
        end_sec = cursor_sec + duration_sec
        all_pcm.extend(pcm)

        silence_frames = int(sample_rate * (pause_ms / 1000.0))
        all_pcm.extend(b"\x00\x00" * silence_frames)
        cursor_sec = end_sec + (silence_frames / sample_rate)

        meta_chunks.append({
            "id": chunk_id,
            "section": section,
            "model": used_model,
            "start": round(start_sec, 3),
            "end": round(end_sec, 3),
            "duration": round(duration_sec, 3),
            "pause_after_ms": pause_ms,
            "text": text,
        })
        print(f"[ok] {chunk_id} done via {used_model} ({duration_sec:.2f}s)")

    with wave.open(str(voiceover_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit PCM
        wf.setframerate(sample_rate)
        wf.writeframes(all_pcm)

    meta = {
        "episode": script.get("episode", ""),
        "title": script.get("title", ""),
        "voice": args.voice,
        "sample_rate": sample_rate,
        "total_duration": round(cursor_sec, 3),
        "chunks": meta_chunks,
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[done] Saved {voiceover_path} ({cursor_sec:.2f}s) and {meta_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
