#!/usr/bin/env python3
"""Cross-platform poller waiting for all expected WAV files and receipt.json to stabilize.

Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Wait for all narration WAVs and receipt.json.")
    parser.add_argument("--job-dir", required=True, help="Job directory containing audio/segments.json")
    parser.add_argument("--timeout", type=int, default=600, help="Timeout in seconds (default: 600)")
    parser.add_argument("--poll-interval", type=float, default=5.0, help="Polling interval in seconds")
    parser.add_argument("--min-bytes", type=int, default=15000, help="Minimum valid WAV size in bytes")
    args = parser.parse_args()

    job_dir = Path(args.job_dir).expanduser().resolve()
    segments_path = job_dir / "audio" / "segments.json"
    raw_dir = job_dir / "audio" / "raw"

    if not segments_path.exists():
        sys.exit(f"[ERROR] Missing segments.json: {segments_path}")

    segments = json.loads(segments_path.read_text(encoding="utf-8"))
    expected = [f"{s['id']}.wav" for s in segments]

    t0 = time.time()
    last_count = -1

    while time.time() - t0 < args.timeout:
        present = [f for f in expected if (raw_dir / f).exists() and (raw_dir / f).stat().st_size >= args.min_bytes]
        rec_path = raw_dir / "receipt.json"
        rec_ready = rec_path.exists() and rec_path.stat().st_size >= 20

        if len(present) != last_count:
            print(
                f"[{int(time.time() - t0)}s] {len(present)}/{len(expected)} WAVs ready (receipt={rec_ready})",
                flush=True,
            )
            last_count = len(present)

        if len(present) == len(expected) and rec_ready:
            snap1 = {f: (raw_dir / f).stat().st_size for f in expected}
            snap1["receipt.json"] = rec_path.stat().st_size
            time.sleep(3.0)
            snap2 = {f: (raw_dir / f).stat().st_size for f in expected}
            snap2["receipt.json"] = rec_path.stat().st_size
            if snap1 == snap2:
                print(
                    json.dumps(
                        {
                            "status": "ALL_READY",
                            "count": len(expected),
                            "elapsed_sec": round(time.time() - t0, 1),
                            "raw_dir": str(raw_dir),
                        },
                        ensure_ascii=False,
                    )
                )
                sys.exit(0)

        time.sleep(args.poll_interval)

    print(
        json.dumps(
            {
                "status": "TIMEOUT",
                "expected": expected,
                "present": [f for f in expected if (raw_dir / f).exists()],
                "receipt_exists": (raw_dir / "receipt.json").exists(),
            },
            ensure_ascii=False,
        )
    )
    sys.exit(2)


if __name__ == "__main__":
    main()
