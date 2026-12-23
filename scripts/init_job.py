#!/usr/bin/env python3
"""Initialize a standardized voice generation job folder from voice.config.json and segments JSON.

Cross-platform (macOS / Windows / Linux), Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config" / "voice.config.json"
TEMPLATE_PATH = ROOT / "templates" / "REQUEST_narration.tpl.md"


def load_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        sys.exit(f"[ERROR] Failed to read JSON {path}: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize a voice narration job.")
    parser.add_argument("--job-id", required=True, help="Unique job identifier, e.g. 20261223_demo")
    parser.add_argument("--segments", required=True, help="Path to segments JSON file")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="Path to voice.config.json")
    parser.add_argument("--jobs-root", default=str(ROOT / "jobs"), help="Root directory for jobs")
    args = parser.parse_args()

    cfg_path = Path(args.config).expanduser().resolve()
    if not cfg_path.exists():
        sys.exit(
            f"[ERROR] Missing config file: {cfg_path}\n"
            f"Please copy config/voice.config.example.json to config/voice.config.json and fill in your voice settings."
        )

    seg_src = Path(args.segments).expanduser().resolve()
    if not seg_src.exists():
        sys.exit(f"[ERROR] Missing segments file: {seg_src}")

    cfg = load_json(cfg_path)
    segments = load_json(seg_src)
    if not isinstance(segments, list) or not segments:
        sys.exit("[ERROR] segments JSON must be a non-empty list of {id, label, text} objects.")

    for idx, seg in enumerate(segments, 1):
        if not isinstance(seg, dict) or not seg.get("id") or not seg.get("text"):
            sys.exit(f"[ERROR] Segment #{idx} must contain non-empty 'id' and 'text'.")

    job_dir = Path(args.jobs_root).expanduser().resolve() / args.job_id
    audio_dir = job_dir / "audio"
    raw_dir = audio_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    segments_dest = audio_dir / "segments.json"
    segments_dest.write_text(json.dumps(segments, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    ref_path = str(cfg.get("reference_audio_path", "")).strip()
    ref_url = str(cfg.get("reference_url", "")).strip()
    if ref_url:
        ref_policy = f"优先沿用参考 URL：`{ref_url}`；若链接失效或返回 403/404，则重新上传 `{ref_path}` 换取新链接继续使用。"
        ref_short = f"优先用参考链接 `{ref_url}`，若失效则重新上传 `{ref_path}`"
    else:
        ref_policy = f"上传本地参考母本 `{ref_path}` 获取有效链接并使用。"
        ref_short = f"上传参考母本 `{ref_path}` 使用"

    expected_lines = "\n".join(f"  - `{seg['id']}.wav`" for seg in segments)
    first_id, last_id = segments[0]["id"], segments[-1]["id"]

    request_md = TEMPLATE_PATH.read_text(encoding="utf-8")
    replacements = {
        "{{JOB_ID}}": args.job_id,
        "{{SEGMENT_COUNT}}": str(len(segments)),
        "{{VOICE_NAME}}": str(cfg.get("voice_name", "自定义音色")),
        "{{TOOL_NAME}}": str(cfg.get("tool_name", "audio_to_audio_plus")),
        "{{REFERENCE_AUDIO_PATH}}": ref_path,
        "{{REFERENCE_URL_POLICY}}": ref_policy,
        "{{SPEAKING_STYLE}}": str(cfg.get("speaking_style", "自然口语、节奏清晰、各段声线一致")),
        "{{PRONUNCIATION_NOTES}}": str(cfg.get("pronunciation_notes", "常见英文与数字按自然口语发音")),
        "{{RAW_DIR}}": str(raw_dir),
        "{{SEGMENTS_PATH}}": str(segments_dest),
        "{{EXPECTED_FILE_LIST}}": expected_lines,
        "{{RECEIPT_PATH}}": str(raw_dir / "receipt.json"),
    }
    for key, val in replacements.items():
        request_md = request_md.replace(key, val)

    request_dest = audio_dir / "REQUEST_narration.md"
    request_dest.write_text(request_md, encoding="utf-8")

    voice_name = str(cfg.get("voice_name", "自定义音色"))
    tool_name = str(cfg.get("tool_name", "audio_to_audio_plus"))
    dispatch_prompt = (
        f"请严格按照 `{request_dest}` 与 `{segments_dest}` 的要求，"
        f"使用「{voice_name}」（`{tool_name}`，{ref_short}；纯净人声无 BGM），"
        f"逐字生成 `{first_id}.wav` 到 `{last_id}.wav` 保存到 `{raw_dir}`，"
        f"全部解码自检无误后在同目录写入 `receipt.json`（`status: \"DONE\"`）。"
    )
    dispatch_path = audio_dir / "doubao_dispatch_prompt.txt"
    dispatch_path.write_text(dispatch_prompt + "\n", encoding="utf-8")

    summary = {
        "status": "JOB_INITIALIZED",
        "job_dir": str(job_dir),
        "segments_count": len(segments),
        "request_file": str(request_dest),
        "segments_file": str(segments_dest),
        "raw_dir": str(raw_dir),
        "dispatch_prompt_file": str(dispatch_path),
        "dispatch_prompt": dispatch_prompt,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
