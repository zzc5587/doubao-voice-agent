#!/usr/bin/env python3
"""Cross-platform 6-point audio QA verifier for generated narration WAVs and receipt.json.

Uses Python 3 standard library + optional system ffmpeg/ffprobe for full decode & loudness checks.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "voice.config.json"


def compute_pcm16_stats(wav_path: Path) -> dict:
    """Compute duration, RMS (dBFS), and Peak (dBFS) using stdlib wave for standard PCM WAVs."""
    with wave.open(str(wav_path), "rb") as wf:
        ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr = wf.getframerate()
        nf = wf.getnframes()
        dur = nf / float(sr) if sr else 0.0
        stats = {
            "channels": ch,
            "sample_width_bytes": sw,
            "sample_rate": sr,
            "duration_sec": round(dur, 3),
        }
        if sw == 2 and nf > 0:
            raw = wf.readframes(nf)
            count = len(raw) // 2
            samples = struct.unpack(f"<{count}h", raw)
            peak = max(abs(s) for s in samples) / 32768.0
            rms = math.sqrt(sum((s / 32768.0) ** 2 for s in samples) / count)
            stats["rms_dbfs"] = round(20.0 * math.log10(max(rms, 1e-12)), 2)
            stats["peak_dbfs"] = round(20.0 * math.log10(max(peak, 1e-12)), 2)
        return stats


def ffmpeg_decode_check(ffmpeg_bin: str, wav_path: Path) -> tuple[bool, str]:
    r = subprocess.run([ffmpeg_bin, "-v", "error", "-i", str(wav_path), "-f", "null", "-"], capture_output=True, text=True)
    return r.returncode == 0, r.stderr.strip()


def ffprobe_info(ffprobe_bin: str, wav_path: Path) -> dict:
    r = subprocess.run(
        [ffprobe_bin, "-v", "error", "-show_entries", "format=duration:stream=codec_name,sample_rate,channels", "-of", "json", str(wav_path)],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return {"ffprobe_error": r.stderr.strip()}
    data = json.loads(r.stdout)
    stream = (data.get("streams") or [{}])[0]
    fmt = data.get("format") or {}
    return {
        "codec": stream.get("codec_name"),
        "sample_rate": int(stream["sample_rate"]) if stream.get("sample_rate") else None,
        "channels": int(stream["channels"]) if stream.get("channels") else None,
        "duration_sec": round(float(fmt["duration"]), 3) if fmt.get("duration") else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 6-point QA verification on generated narration WAVs.")
    parser.add_argument("--job-dir", required=True, help="Job directory containing audio/segments.json and audio/raw/")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="Optional path to voice.config.json")
    args = parser.parse_args()

    job_dir = Path(args.job_dir).expanduser().resolve()
    audio_dir = job_dir / "audio"
    raw_dir = audio_dir / "raw"
    segments_path = audio_dir / "segments.json"
    receipt_path = raw_dir / "receipt.json"

    if not segments_path.exists():
        sys.exit(f"[ERROR] Missing segments.json: {segments_path}")

    cfg = {}
    cfg_path = Path(args.config).expanduser().resolve()
    if cfg_path.exists():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    min_bytes = int(cfg.get("min_wav_bytes", 15000))
    max_rms_spread = float(cfg.get("max_rms_spread_db", 2.5))
    expected_tool = str(cfg.get("tool_name", "")).strip()

    segments = json.loads(segments_path.read_text(encoding="utf-8"))
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")

    issues: list[str] = []
    warnings: list[str] = []

    receipt = None
    if not receipt_path.exists():
        issues.append("Missing receipt.json in audio/raw/")
    else:
        try:
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            if receipt.get("status") != "DONE":
                issues.append(f"receipt.json status is '{receipt.get('status')}', expected 'DONE'")
            if expected_tool and receipt.get("tool") and receipt.get("tool") != expected_tool:
                issues.append(f"receipt.json tool='{receipt.get('tool')}' does not match config '{expected_tool}'")
        except Exception as exc:
            issues.append(f"Failed to parse receipt.json: {exc}")

    seg_reports = []
    rms_values = []
    total_dur = 0.0

    for seg in segments:
        sid = seg["id"]
        wav_path = raw_dir / f"{sid}.wav"
        item: dict = {"id": sid, "file": str(wav_path), "ok": True, "errors": []}

        if not wav_path.exists():
            item["ok"] = False
            item["errors"].append("File missing")
            issues.append(f"{sid}.wav is missing")
            seg_reports.append(item)
            continue

        size_b = wav_path.stat().st_size
        item["size_bytes"] = size_b
        if size_b < min_bytes:
            item["ok"] = False
            item["errors"].append(f"File too small ({size_b} bytes < {min_bytes})")
            issues.append(f"{sid}.wav is suspiciously small ({size_b} bytes)")

        if ffmpeg_bin:
            dec_ok, dec_err = ffmpeg_decode_check(ffmpeg_bin, wav_path)
            item["ffmpeg_decode_ok"] = dec_ok
            if not dec_ok:
                item["ok"] = False
                item["errors"].append(f"ffmpeg decode failed: {dec_err}")
                issues.append(f"{sid}.wav failed ffmpeg decode check")
        else:
            warnings.append("ffmpeg not found in PATH; skipped full container decode check")

        if ffprobe_bin:
            item["ffprobe"] = ffprobe_info(ffprobe_bin, wav_path)

        try:
            pcm_stats = compute_pcm16_stats(wav_path)
            item.update(pcm_stats)
            if "rms_dbfs" in pcm_stats:
                rms_values.append(pcm_stats["rms_dbfs"])
                if pcm_stats["rms_dbfs"] < -45.0:
                    item["ok"] = False
                    item["errors"].append(f"Near-silent audio ({pcm_stats['rms_dbfs']} dBFS)")
                    issues.append(f"{sid}.wav appears near-silent ({pcm_stats['rms_dbfs']} dBFS)")
            if pcm_stats.get("duration_sec"):
                total_dur += float(pcm_stats["duration_sec"])
        except wave.Error:
            # Non-PCM WAV container: rely on ffprobe duration if available
            dur = (item.get("ffprobe") or {}).get("duration_sec")
            if dur:
                item["duration_sec"] = dur
                total_dur += float(dur)
            else:
                warnings.append(f"{sid}.wav is not standard PCM WAV; stdlib wave stats skipped")

        seg_reports.append(item)

    rms_spread = round(max(rms_values) - min(rms_values), 2) if len(rms_values) >= 2 else 0.0
    if rms_spread > max_rms_spread:
        warnings.append(f"RMS spread across segments is {rms_spread} dB (> {max_rms_spread} dB threshold)")

    warnings.append("ASR verbatim check is external/optional; run local ASR (e.g. Whisper/SenseVoice) or spot-listen to confirm intact final syllables.")

    report = {
        "ok": len(issues) == 0,
        "job_dir": str(job_dir),
        "segments_total": len(segments),
        "segments_passed": sum(1 for s in seg_reports if s["ok"]),
        "total_duration_sec": round(total_dur, 3),
        "rms_spread_db": rms_spread,
        "issues": issues,
        "warnings": sorted(set(warnings)),
        "segments": seg_reports,
    }

    report_path = audio_dir / "qa_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
