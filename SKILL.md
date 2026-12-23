---
name: doubao-voice-agent
description: Cross-platform workflow for coding agents (Codex, Claude Code, Cursor, Antigravity) to drive the local Doubao Work desktop client using a user-configured reference voice, generate clean multi-segment narration WAVs without BGM, wait for receipt completion, and run 6-point audio QA verification.
---

# Doubao Voice Agent Skill

Use this skill whenever the user wants to generate consistent, clean, multi-segment voiceover WAVs using their own reference voice via a local Doubao Work desktop client (or compatible voice-cloning desktop agent).

## Workflow

1. **Verify configuration**: Ensure `config/voice.config.json` exists (copied from `config/voice.config.example.json` with the user's own `voice_name`, `reference_audio_path`, and optional `reference_url`). Never invent or hardcode personal paths or voices.
2. **Lock script first (Gate A)**: Confirm the exact verbatim narration script with the user before triggering TTS. Keep natural punctuation in `segments.json` even if downstream captions omit punctuation.
3. **Initialize job**:
   ```bash
   python3 scripts/init_job.py --job-id <JOB_ID> --segments <SEGMENTS_JSON_PATH>
   ```
4. **Drive desktop client safely**: Bring the configured desktop app to the foreground, take a screenshot to verify it is focused and local file access is enabled, paste the short dispatch prompt from `jobs/<JOB_ID>/audio/doubao_dispatch_prompt.txt`, submit it, and take a confirmation screenshot showing active processing.
5. **Wait for stable files**:
   ```bash
   python3 scripts/wait_for_receipt.py --job-dir jobs/<JOB_ID> --timeout 600
   ```
6. **Verify 6-point QA**:
   ```bash
   python3 scripts/verify_audio.py --job-dir jobs/<JOB_ID>
   ```
   Check completeness, decode health, RMS consistency across segments, receipt metadata, and (if local ASR is available) verbatim coverage and intact final syllables.
7. **Targeted repair only**: If a single segment fails QA, regenerate only that full semantic segment. Never regenerate unaffected segments and never splice single words.

Read [AGENT_PROMPT.md](AGENT_PROMPT.md) for the complete operational standard.
