# Doubao Voice Agent（通用豆包音色自动化生成与验收工具包）

一套**跨平台、不绑定特定 AI 工具**的标准化工作流，用来让 **Codex / Claude Code / Cursor / Antigravity** 等任意 Coding Agent 自动操控本机豆包工作台（或兼容的桌面语音 Agent），按固定参考音色逐段生成纯净口播 WAV，并完成自动化解码、响度一致性与完整性验收。

## 为什么用这套工作流？

- **零手打、零串词**：不直接把大段口播贴进聊天框，而是通过 `init_job.py` 生成结构化的 `segments.json` + `REQUEST_narration.md`，再向豆包发一句极短指令，彻底避免丢段、改词或带入 BGM。
- **跨平台通用**：全部辅助脚本仅依赖 Python 3 标准库（验收音频解码与响度时调用系统 `ffmpeg` / `ffprobe`），兼容 macOS / Windows / Linux。
- **隐私与配置解耦**：个人声音母本路径、参考链接全部写在本地 `config/voice.config.json`（已被 `.gitignore` 忽略），仓库本身可直接安全复用与公开分享。
- **内置 6 项硬验收与定点补录原则**：自动监测落盘、验证可解码性、对比各段音量一致性；某一段出问题只补录单段，绝不整稿重做。

---

## 30 秒上手（给人类 & 给 Codex）

### 1. 克隆仓库并填写你自己的音色配置

```bash
git clone <你的仓库地址> doubao-voice-agent
cd doubao-voice-agent
cp config/voice.config.example.json config/voice.config.json
```

打开 `config/voice.config.json`，改成你自己的声音名称和本地母本音频路径（例如 `./samples/my_voice.wav`）。

### 2. 直接把本仓库交给 Codex / Claude Code / 任意 Agent

只要把仓库路径或 Git 链接发给你的 Agent，然后对它说：

> 请先阅读本仓库的 `AGENT_PROMPT.md`，按其中流程为下面这段口播正文生成语音并完成全部验收：
> （粘贴你的口播正文）

Agent 会自动完成：
1. 调用 `scripts/init_job.py` 创建独立任务目录、写入 `segments.json` 与 `REQUEST_narration.md`，并输出发给豆包的标准短指令；
2. 按当前操作系统将本机豆包桌面端拉到前台、确认已开启本地文件访问，提交短指令并截屏核实进入运行态；
3. 调用 `scripts/wait_for_receipt.py` 等待全部 WAV 与 `receipt.json` 落盘且体积稳定；
4. 调用 `scripts/verify_audio.py` 完成解码、时长、音量（RMS）一致性校验并输出 `qa_report.json`；
5. 若发现个别段落异常，仅定点补录该段，最后向你交付验收报告。

---

## 目录结构

```text
doubao-voice-agent/
├── README.md                       # 快速上手说明
├── AGENT_PROMPT.md                 # 给 Codex / Claude Code 等 Agent 的完整执行 SOP
├── SKILL.md                        # 标准 Agent Skill 定义（支持 Skills 的工具可直接加载）
├── LICENSE                         # MIT 协议
├── config/
│   └── voice.config.example.json   # 音色与工具配置模板（复制为 voice.config.json 使用）
├── templates/
│   ├── segments.example.json       # 分段口播正文示例
│   └── REQUEST_narration.tpl.md    # 给豆包工作台读取的标准化任务书模板
└── scripts/
    ├── init_job.py                 # 初始化任务目录、渲染任务书并打印发给豆包的短指令
    ├── wait_for_receipt.py         # 跨平台轮询等待全部 WAV 与 receipt.json 稳定落盘
    └── verify_audio.py             # 跨平台音频验收（可解码性、时长、RMS、峰值、回执校验）
```

---

## 环境依赖

- **必需**：Python 3.9+（仅用标准库，无需 `pip install`）
- **必需**：本机已安装并登录支持本地文件读写的桌面版豆包工作台（或其他兼容的语音生成桌面客户端）
- **推荐**：系统已安装 `ffmpeg` 和 `ffprobe`（用于解码完整性校验与响度/RMS 分析）
- **可选**：本地 ASR 工具（如 Whisper / SenseVoice / Faster-Whisper，用于逐字完整度与尾字核对）
