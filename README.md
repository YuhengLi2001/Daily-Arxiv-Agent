# Local RAG Paper Digest

这个项目把三个目标串起来了：

1. 把推荐的 GitHub 微调项目 `LLaMA-Factory` 下载到本地，作为后续放大训练能力的基础。
2. 在当前这台 Windows + GTX 1650 4GB 机器上，先落地一个能跑通的本地小模型方案，并做微调与兼容性测试。
3. 把本地模型接入业务流程：每天抓取 arXiv 中与 RAG 相关的新论文，下载 PDF，生成中文总结，并通过 SMTP 发到邮箱。

## 为什么当前默认用小模型

当前机器只有 `GTX 1650 4GB`，不适合在 Windows 原生环境下直接跑较重的 QLoRA 流程。为了尽快把业务跑通，这里默认使用：

- 基础模型：`Qwen/Qwen2.5-0.5B-Instruct`
- 适配方式：本地 LoRA 微调
- 推理方式：`transformers + peft`

这样可以先完成本地兼容验证与业务集成。后续如果迁移到更强的 GPU 或 Linux / WSL2 环境，可以直接复用本项目里的数据与提示词，再切换到 `LLaMA-Factory` 做更正规的训练。

## 一次性初始化

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\bootstrap.ps1
```

这会创建 `.venv`、安装依赖，并下载 `LLaMA-Factory` 源码快照到 `third_party\LLaMA-Factory`。

## 常用命令

```powershell
.\.venv\Scripts\python.exe .\scripts\download_model.py
.\.venv\Scripts\python.exe .\scripts\train_adapter.py
.\.venv\Scripts\python.exe .\scripts\run_eval.py
.\.venv\Scripts\python.exe .\scripts\run_daily_digest.py
```

## 质量闸门与 Agent Workflow

现在业务脚本在发信前会自动做一次质量检查：

- 如果 `outputs\eval_report.json` 已存在且 `passed=true`，直接进入业务流程
- 如果没有评测报告，会先自动跑评测
- 如果评测不通过，流程会拒绝发信

日报流程会把 agent 轨迹输出到 `outputs\workflow_YYYY-MM-DD.json`，当前包含：

- `quality-gate-agent`
- `paper-scout-agent`
- `pdf-ingest-agent`
- `summary-agent`
- `mailer-agent`

这份 trace 很适合后续写进项目说明或简历材料。

## 邮件 MCP 方案

当前仓库已经安装并预留了一个适合网易邮箱的通用邮件 MCP 方案：

- 推荐实现：`simple-email-mcp`
- 配置模板：`configs\mcp\simple-email-mcp.accounts.example.json`
- 接入说明：`configs\mcp\README.md`

这个 MCP 支持任意标准 `IMAP/SMTP` 邮箱，因此可以接网易邮箱、Gmail、企业邮箱等。需要注意的是，网易邮箱通常需要“客户端授权码”，单纯网页已登录并不能替代 SMTP/IMAP 授权。

## 邮件配置

先复制 `.env.example` 为 `.env`，至少补齐：

```env
SMTP_HOST=
SMTP_PORT=465
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_SENDER=
SMTP_RECIPIENT=
```

如果还没准备好真实邮箱账号，保持 `MAIL_DRY_RUN=true` 即可，脚本会把邮件内容写到 `outputs\last_email_preview.eml`，方便我们先做本地验收。
