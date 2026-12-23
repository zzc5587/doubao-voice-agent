# 语音生成任务书（{{JOB_ID}}）

只生成本期 {{SEGMENT_COUNT}} 段原始口播 WAV 与 `receipt.json`，后续对齐、剪辑与验收由主控脚本完成。

## 一、音色与工具硬要求
- 严格使用指定音色：**{{VOICE_NAME}}**（工具：`{{TOOL_NAME}}`），严禁切换到其他预设音色或带背景音乐的模板。
- 参考母本音频：`{{REFERENCE_AUDIO_PATH}}`
- 参考链接策略：{{REFERENCE_URL_POLICY}}
- **纯净人声，不加任何背景音乐（no BGM）**。
- 只使用既有额度；如遇到付费、充值、会员升级弹窗或额度不足，立刻停止并说明，不要付费，不要更换音色。

## 二、朗读与节奏要求（非朗读说明，切勿读出）
- 风格定位：{{SPEAKING_STYLE}}
- **逐字照读 `segments.json` 中每段的 `text`**，不增字、不漏字、不改字，不加开场白或结束语，不读分段编号（例如不要读“S01”）。
- 开头不抢读、不吞字；结尾完整读出最后一个字，绝不截断尾音。
- 发音提示（不朗读）：{{PRONUNCIATION_NOTES}}
- 不要强行 `atempo` 变速，不要硬裁静音导致截断起音或尾音。

## 三、落盘路径与输出清单
- 唯一可写目录：`{{RAW_DIR}}`
- 读取正文清单：`{{SEGMENTS_PATH}}`
- 逐段生成并保存以下 {{SEGMENT_COUNT}} 个 WAV 文件：
{{EXPECTED_FILE_LIST}}
- 全部 WAV 落盘且自检可解码无空文件后，在同目录写入 `{{RECEIPT_PATH}}`，记录：
  - `tool`（实际调用工具名）
  - `voice`（音色名）
  - `reference_url`（本次实际使用的参考链接）
  - `segments`（每段含 `id`、`file`、`duration_sec`、`status`、`url`）
  - `total_duration_sec`
  - `status`（全部完成写 `"DONE"`）
