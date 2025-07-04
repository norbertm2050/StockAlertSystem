# 📈 BreakoutAnalysis - 中文版

### *在其他人之前，先知道股市在发生什么变化。*

BreakoutAnalysis 是一个自动化股票提醒系统，它每天早上自动唤醒，扫描数千只美股，找出那些有大幅异动的股票，然后直接向你的 Discord 或邮件列表发送详细的简报 —— 包含 AI 生成的分析、新闻标题和图表截图。

不用再整天盯着屏幕了。只需打开 Discord 就能看到值得关注的内容。

---

## 最新部署改进

这个分支包含面向部署的更新，可以在配置 Discord 或邮件通知之前，将 BreakoutAnalysis 作为无头 Docker worker 运行：

- Docker 和 Compose 支持，无需入站 Web 端口。
- 支持通过环境变量配置 Alpaca、Gemini、OpenAI 兼容 API、Discord 和本地输出路径。
- 本地 Markdown 备份报告存储在 `local_reports/YYYY-MM-DD/`，因此即使没有 Discord/邮件，也能看到提醒和市场简报。
- 整合的市场筛选报告，在一个文件中同时显示盘前跳空和常规交易时段的涨幅股票。
- 在 America/Los_Angeles 时间 6:00 到 6:25 之间定时运行盘前整合筛选报告。
- 通过 `ANALYSIS_OUTPUT_LANGUAGE=zh-CN` 支持中文输出。
- TradingView 新闻查找修复，优先使用筛选器的交易所前缀，防止 NYSE 符号出现错误的 422 错误。

运行时文件（如 `.env`、`analysis/`、`local_reports/` 和 `assets/`）被 git 故意忽略。

---

## 🔍 什么是 Breakout（突破）？

**突破** 指的是一只股票做出突然、决定性的变动 —— 通常是在高成交量下的大幅价格上涨。突破很重要，因为它们通常表明某些重要事情正在发生：盈利超预期、产品发布、收购传闻或市场情绪转变。

真正突破（与随机噪音相比）的关键信号：
- 📈 **大幅价格变动** —— 股票今天显著上涨（例如 6%+）
- 🔊 **异常高的成交量** —— 交易量远超过正常水平（是 10 天平均的 2-3 倍）
- 💰 **真实公司** —— 不是那些只靠空气波动的仙股或微盘股

BreakoutAnalysis 每 15 分钟在市场时段精确筛选这些特征。

---

## 🧠 工作原理

```
 ┌─────────────────────────────┐
 │   TradingView 筛选器        │  实时扫描数千只美股
 │  (市场 + 盘前)             │
 └────────────┬────────────────┘
              │  通过筛选的股票
              ▼
 ┌─────────────────────────────┐
 │   Alpaca 历史数据质量筛选   │  检查：这只股票在过去 1-5
 │                            │  年内是否真的强势？
 └────────────┬────────────────┘
              │  高质量的突破候选股
              ▼
 ┌─────────────────────────────┐
 │   AI 分析 (Gemini/GPT)     │  用简单的英语总结它
 │   + 新闻收集               │  为什么会变动
 └────────────┬────────────────┘
              │
              ▼
 ┌─────────────────────────────┐
 │   Discord 和邮件提醒       │  发送包含图表、新闻
 │   + 图表截图               │  和 AI 分析的丰富通知
 └─────────────────────────────┘
```

---

## 🔧 这里的“检测突破”意味着什么？

BreakoutAnalysis 使用分两个阶段应用的**可配置筛选器**来识别突破候选股：

### 第一阶段 —— 筛选器 *(通过 TradingView 实时应用)*

这是一只股票甚至进入考虑范围所需通过的基本标准：

| 筛选 | 默认值 | 含义 |
|------|---------|------|
| **最小涨幅** | +6% | 股票今天至少上涨 6% |
| **最小成交量** | 1,000,000 | 至少交易了 100 万股 |
| **最小相对成交量** | 2× | 交易量是其 10 天平均的 2 倍以上 |
| **价格范围** | $0.50 – $100 | 避开仙股和极高价格的股票 |
| **市值（非科技股）** | $200M+ | 过滤掉大多数微盘噪音 |

对于**大盘股（>100亿美元市值）**，最小涨幅为 6%。
对于**小盘股**，门槛设置得更高，为 10% —— 因为小盘股需要更强的变动才能表明真正的突破。

### 第二阶段 —— 历史质量筛选 *(由 Alpaca 提供)*

在第一阶段之后，系统会检查每只股票的**1年和5年价格历史记录**。长期表现疲弱的股票会被过滤掉 —— 这有助于避免那些反复暴涨暴跌的“垃圾”异动股。

> **你可以调整所有这些筛选器**，在 `config/config.json` 中的 `screeners.filters` 下进行设置。
> 无需编码 —— 只需更改数字并重启机器人即可。

---

## 🛠️ 背后的工具

### TradingView
[TradingView](https://tradingview.com) 是世界上最受欢迎的股票图表和筛选平台，有数百万交易者使用。BreakoutAnalysis 使用 TradingView 的筛选器 API 几秒钟内扫描整个美股市场 —— 与专业交易者使用的数据相同。

- **市场筛选器** —— 在常规市场时段（美东时间上午 9:30 — 下午 4:00）进行扫描
- **盘前筛选器** —— 在开盘前（美东时间上午 4:00 — 9:30）进行扫描，以捕捉早期的跳空
- 可选：TradingView 账户，用于发送带有每个提醒的**图表截图**（请参阅设置）

### Alpaca
[Alpaca](https://alpaca.markets) 是一个免佣金经纪商和市场数据提供商，提供免费的开发者 API。BreakoutAnalysis 使用 Alpaca 做两件事：

1. **历史股票数据** —— 过滤掉表现疲弱的股票，确认股票长期有真正的实力
2. **当前报价数据** —— 在发送提醒之前验证实时价格

Alpaca 有一个**免费层级**（IEX 数据源 —— 对筛选非常有效）和一个**高级层级**（SIP 数据源 —— 所有美国交易所的整合数据，推荐用于最佳准确性）。

| Alpaca 方案 | 成本 | 数据覆盖范围 |
|-------------|------|-------------|
| 免费 | $0 | 仅限 IEX 交易所 —— 适合入门 |
| Algo Trader | ~$9/月 | **SIP —— 所有美国交易所** ⭐ 推荐 |

### AI 分析 (Gemini / GPT)
每个突破候选股都会由 AI 模型分析，该模型读取实时新闻，并就*为什么*股票在变动、需要关注的价位和关键风险撰写简洁的解释。支持：
- **Google Gemini**（可在 [aistudio.google.com](https://aistudio.google.com) 获取免费层级）
- **OpenAI GPT-4**（付费，可在 [platform.openai.com](https://platform.openai.com) 获取）
- **本地模型** 通过 Ollama（Llama 3.2 Vision、DeepSeek-R1 —— 在你自己的机器上运行，无需 API 密钥）

### Discord
每一个突破都会触发一个丰富的 Discord 通知，包含股票代码、价格、变动百分比、成交量、行业、AI 分析、新闻标题和 TradingView 图表图像。一个频道用于单个股票提醒，另一个用于每日市场简报。

---

## 💬 你会得到什么

**☀️ 早间市场简报** —— 在市场开盘前，一个由 Gemini 驱动的摘要会发送到你的 Discord 和邮件，覆盖标准普尔 500、纳斯达克、道琼斯、VIX 以及当天的任何关键事件（美联储会议、CPI 发布、盈利等）。

**🌇 午间市场简报** —— 中午，第二个简报回顾当天的进展以及一天剩余时间需要关注的内容。

**📧 早间邮件摘要（太平洋时间 7–8 点）** —— 自盘前开盘以来检测到的顶级突破股票的精选邮件，包含 AI 分析、新闻和图表图像。

**📧 午间邮件摘要（太平洋时间 12–1 点）** —— 第二批次，覆盖在上午时段检测到但未在第一封邮件中的任何新突破。

**在市场时段**（每 15 分钟）：**Discord 股票提醒** 针对每个检测到的新突破候选股：

```
📊 TICKER  +12.4% | $45.20 | 成交量: 820万 (3.4×)
行业: 科技 | 市值: 21亿美元

🤖 AI 分析:
TICKER 在宣布与...合作后正在飙升...
关键阻力位在 $48。注意开盘时的成交量...

📰 新闻:
  • "TICKER 在重大合作协议后飙升 12%" —— 彭博社
  • "分析师将 TICKER 上调为买入" —— 路透社

📷 [TradingView 图表图像]
```

---

## 📸 截图

### ☀️ 早间市场简报
![早间市场简报 —— 在开盘前发送的标准普尔 500、纳斯达克、道琼斯、VIX 和当天关键事件](docs/screenshots/am_market_briefing.png)

### 🌇 午间市场简报
![午间市场简报 —— 包含指数水平和一般市场状况的午间市场回顾](docs/screenshots/pm_market_briefing.png)

### 📊 股票提醒 —— Discord 卡片

![NIO 股票提醒 – 首次调整后季度盈利提醒上涨 10.14%，包含 AI 交易计划](docs/screenshots/stock_alert_nio.png)

![SEDG 股票提醒 – 在巴克莱上调和出口扩张新闻后上涨 10.43%](docs/screenshots/stock_alert_sedg.png)

![ASTS 股票提醒](docs/screenshots/stock_alert_asts.png)

![BBAI 股票提醒](docs/screenshots/stock_alert_bbai.png)

有关完整的分步指南，请参阅 **[SETUP.md](SETUP.md)**。

---

## 🚀 Docker 快速开始

Docker 是在服务器上运行这个分支的推荐方式。该服务是一个后台 worker，不发布任何主机端口。

```bash
git clone https://github.com/your-username/BreakoutAnalysis.git
cd BreakoutAnalysis
cp .env.example .env
```

使用你的本地凭据编辑 `.env`：

```bash
ALPACA_API_KEY=your_alpaca_key
ALPACA_API_SECRET=your_alpaca_secret
ALPACA_TRADING_BASE_URL=https://paper-api.alpaca.markets/v2
ALPACA_USE_PAPER=true
ALPACA_DATA_FEED=iex

GEMINI_API_KEY=your_gemini_key
OPENAI_API_KEY=your_openai_compatible_key
OPENAI_BASE_URL=https://your-openai-compatible-endpoint.example/v1
LLM_CURRENT_MODEL=gemini-2.5-pro
ANALYSIS_OUTPUT_LANGUAGE=zh-CN

LOCAL_MARKDOWN_ENABLED=true
LOCAL_MARKDOWN_DIR=/app/local_reports
NEWS_SUMMARIZE_ARTICLES=false
```

启动 worker：

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f breakoutanalysis
```

生成的报告在本地写入：

```text
local_reports/YYYY-MM-DD/HHMMSS-notifications.md
local_reports/YYYY-MM-DD/HHMMSS-screening-all.md
analysis/YYYY-MM-DD/analysis.json
```

手动报告命令：

```bash
docker compose exec breakoutanalysis python scripts/run_screening_report.py --screener all
docker compose exec breakoutanalysis python scripts/run_manual_report.py --sample-if-empty --limit 1
```

有关更多 Docker 详情，请参阅 [docs/docker-deploy.md](docs/docker-deploy.md)。

---

## 本地 Python 快速开始

**不带 Docker 的简短版本：**
```bash
git clone https://github.com/your-username/BreakoutAnalysis.git
cd BreakoutAnalysis
pip install -r requirements.txt
playwright install chromium
cp config/config.example.json config/config.json
# 使用你的凭据编辑 config/config.json
python src/tradealerts.py
```

**入门所需的最低要求：**
- 免费的 [Alpaca](https://alpaca.markets) 账户 + API 密钥
- 免费的 [Google AI Studio](https://aistudio.google.com) API 密钥（Gemini）
- 带有 Webhook URL 的 Discord 服务器

**可选（增加更多价值）：**
- TradingView 账户（用于图表截图）
- Gmail OAuth 凭据（用于邮件提醒）
- Alpaca 高级计划用于 SIP 数据源（更好的数据准确性）

---

## ⚙️ 配置参考

所有设置都在 `config/config.json` 中。复制 `config/config.example.json` 开始。

### 筛选器设置
```json
"filters": {
    "min_change_percent": 6,
    "min_volume": 1000000,
    "min_price": 0.50,
    "max_price": 100,
    "min_relative_volume": 2,
    "large_cap_threshold": 10000000000,
    "large_cap_min_change_percent": 6,
    "small_cap_min_change_percent": 10,
    "min_market_cap_non_tech": 200000000
}
```

### 环境变量
用于在 Docker 或服务器上运行而无需编辑文件：

| 变量 | 它设置什么 |
|----------|-------------|
| `ALPACA_API_KEY` | Alpaca API 密钥 |
| `ALPACA_API_SECRET` | Alpaca API 密钥 |
| `ALPACA_TRADING_BASE_URL` | Alpaca 交易端点，例如模拟交易 |
| `ALPACA_DATA_BASE_URL` | 可选的 Alpaca 市场数据端点覆盖 |
| `ALPACA_USE_PAPER` | 当为 `true` 时使用模拟账户 |
| `ALPACA_DATA_FEED` | `sip` 或 `iex` |
| `GEMINI_API_KEY` | Google Gemini API 密钥 |
| `OPENAI_API_KEY` | OpenAI API 密钥 |
| `OPENAI_BASE_URL` | OpenAI 兼容的 API 基本 URL |
| `LLM_CURRENT_MODEL` | 活动模型名称，例如 `gemini-2.5-pro` 或 OpenAI 兼容模型 |
| `ANALYSIS_OUTPUT_LANGUAGE` | 输出语言，例如 `zh-CN` |
| `LOCAL_MARKDOWN_ENABLED` | 启用本地 Markdown 报告输出 |
| `LOCAL_MARKDOWN_DIR` | 容器内的本地报告目录 |
| `NEWS_SUMMARIZE_ARTICLES` | 启用或禁用文章摘要 |
| `DISCORD_WEBHOOK_URL` | Discord 股票提醒 webhook |
| `DISCORD_REPORT_WEBHOOK_URL` | Discord 市场报告 webhook |
| `TV_CHART_ID` | 用于截图的 TradingView 图表 ID |

---

## 🔌 可选集成

一切都是模块化的。即使某些部分未配置，机器人也能运行：

| 集成 | 是否必须？ | 没有它 |
|-------------|-----------|---------|
| Alpaca API | 可选 | 筛选器运行；历史质量筛选被跳过 |
| LLM (Gemini/OpenAI) | 可选 | 发送提醒但没有 AI 撰写内容 |
| Discord | 可选 | 没有 Discord 通知 |
| TradingView 账户 | 可选 | 没有图表截图 |
| Gmail OAuth | 可选 | 没有邮件通知 |

---

## 📁 项目结构

```
BreakoutAnalysis/
├── Dockerfile
├── docker-compose.yml
├── .env.example                ← 本地 Docker/服务器环境模板
├── config/
│   ├── config.example.json   ← 模板 —— 复制为 config.json 并填写
│   └── config.json           ← 你的凭据（永远不要提交到 git）
├── docs/
│   └── docker-deploy.md       ← Docker 部署和报告命令
├── scripts/
│   ├── run_manual_report.py   ← 立即本地提醒/报告冒烟测试
│   └── run_screening_report.py← 完整筛选器管道 Markdown/JSON 报告
├── src/
│   ├── tradealerts.py        ← 主脚本 —— 运行这个
│   ├── screeners/            ← TradingView 市场和盘前筛选器
│   ├── utils/                ← Alpaca 客户端、配置加载器
│   ├── llms/                 ← AI 模型集成
│   ├── notifications/        ← Discord 提醒
│   ├── reports/              ← 本地筛选报告生成
│   ├── screenshotapi/        ← TradingView 图表截图
│   ├── newscollector/        ← 新闻标题获取
│   └── email/                ← Gmail 提醒发送
├── SETUP.md                  ← 分步设置指南
├── README_CN.md             ← 本文档（中文版）
├── CONTRIBUTING.md
├── DISCLAIMER.md
└── requirements.txt
```

---

## ⚠️ 免责声明

本工具**仅供信息和教育目的**。它不会代表你进行交易，也不是财务建议。过去的突破信号不保证未来的结果。完整详情请参阅 [DISCLAIMER.md](DISCLAIMER.md)。

---

## 📄 许可证

MIT 许可证 —— 请参阅 [LICENSE](LICENSE)。可以免费使用、修改和分享。

# 重构代码

# 更新文档

# 重构代码

# 优化性能

# 改进错误处理

# 更新文档 - 48

# 增强功能 - 129

# 添加验证 - 225

# 添加日志记录 - 8

# 添加日志记录 - 43

# 添加日志记录 - 50

# 改进错误处理 - 158

# 添加日志记录 - 205

# 改进错误处理 - 219

# 改进错误处理 - 382

# 添加日志记录 - 416

# 优化性能 - 509

# 改进错误处理 - 511

# 改进错误处理 - 581

# 添加日志记录 - 592

# 重构代码 - 609

# 补充提交 477
