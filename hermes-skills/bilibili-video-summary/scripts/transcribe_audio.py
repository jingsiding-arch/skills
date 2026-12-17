#!/usr/bin/env python3
"""Local ASR via faster-whisper (fallback when a Bilibili video has no subtitles).

Usage:
    python3 transcribe_audio.py <audio_path> [model_size] [output_txt]

Args:
    audio_path  16 kHz mono WAV (see SKILL.md for the ffmpeg conversion one-liner)
    model_size  tiny|base|small|medium|large (default medium)
    output_txt  path to write timestamped lines (default: print to stdout)

Runs on CPU with int8 quantization and VAD filtering (language=zh, beam_size=5).
Progress goes to stderr so stdout stays clean for piping/redirect.

On Apple Silicon, medium/int8/CPU is roughly realtime — run as a background
process and poll rather than blocking on a short timeout.
"""
import sys
import time

from faster_whisper import WhisperModel

audio = sys.argv[1]
model_size = sys.argv[2] if len(sys.argv) > 2 else "medium"
out_path = sys.argv[3] if len(sys.argv) > 3 else None
compute = "int8"

t0 = time.time()
model = WhisperModel(model_size, device="cpu", compute_type=compute)
print(f"[model loaded] {model_size}/{compute} in {time.time()-t0:.1f}s", file=sys.stderr)

t0 = time.time()
segments, info = model.transcribe(
    audio,
    language="zh",
    beam_size=5,
    vad_filter=True,
    vad_parameters=dict(min_silence_duration_ms=500),
)
print(f"[lang] {info.language} prob={info.language_probability:.2f}", file=sys.stderr)


def fmt(ts):
    h, m, s = int(ts) // 3600, (int(ts) // 60) % 60, int(ts) % 60
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


lines = []
for seg in segments:
    lines.append(f"[{fmt(seg.start)}] {seg.text.strip()}")
    if len(lines) % 40 == 0:
        print(f"[progress] {len(lines)} segs {time.time()-t0:.1f}s", file=sys.stderr)

out = "\n".join(lines) + "\n"
if out_path:
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(out)
    print(
        f"[done] {len(lines)} segs -> {out_path} ({len(out)} chars) in {time.time()-t0:.1f}s",
        file=sys.stderr,
    )
else:
    sys.stdout.write(out)
