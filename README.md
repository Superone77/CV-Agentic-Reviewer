# 简历面试助手 (CV Agentic Reviewer)

面试者上传简历 PDF、填写邮箱（可选期望岗位），后台异步生成 **PaperReview 风格**报告：Summary、Strengths/Weaknesses（分主题）、Detailed comments、Questions（每段经历 5–8 题）、Overall assessment。完成后可邮件通知或凭 Token 打开报告页。

- **V2 设计**：[docs/design-v2-paperreview-style.md](./docs/design-v2-paperreview-style.md)
- **原始 MVP 设计**：[design.md](./design.md)

## 技术栈

- **后端**: FastAPI + pdfplumber/PyMuPDF（PDF 解析，10MB/前 15 页）+ **OCR（Tesseract，支持扫描件）** + DeepSeek API（多步 LLM 流水线生成报告）
- **前端**: 上传页（表单 + 成功页 Token）、报告页（左目录 + 右 6 大模块）
- **存储**: 文件存储 `data/{token}.json`；可选 SMTP 发邮件

## 环境配置

### 方式一：Conda（推荐）

```bash
# 创建并激活环境
conda env create -f environment.yml
conda activate cv_agentic_reviewer
```

### 方式二：pip

Python 3.9+，在项目根目录执行：

```bash
pip install -r backend/requirements.txt
```

### API Key 与可选邮件

复制环境变量示例并编辑 `.env`：

```bash
cp .env.example .env
# 编辑 .env：至少设置 DEEPSEEK_API_KEY；需要发邮件时再填写 SMTP_* 与 BASE_URL
```

**邮件发送（可选）**：**处理完用户简历后，若用户提交时填写了邮箱且已配置 SMTP，将自动向该邮箱发送「报告已就绪」邮件**（主题：Your CV Review is Ready，发件人显示名：CV Agentic Reviewer）。需在项目根目录 `.env` 中配置 SMTP：

| 变量 | 说明 |
|------|------|
| `SMTP_HOST` | SMTP 服务器地址（如 `smtp.qq.com`、`smtp.163.com`、`smtp.gmail.com`） |
| `SMTP_PORT` | 端口，常用 587（TLS）或 465（SSL） |
| `SMTP_USER` | 登录用户名（一般为邮箱） |
| `SMTP_PASSWORD` | 登录密码或授权码 |
| `SMTP_FROM` | 发件人邮箱地址，不填则用 `SMTP_USER` |
| `SMTP_FROM_NAME` | 发件人显示名称（收件箱里看到的「来自」），不填默认为「CV Agentic Reviewer」 |
| `BASE_URL` | 报告链接前缀，如 `https://your-domain.com`，不填默认 `http://127.0.0.1:8000` |

不配置 SMTP 时，报告完成后会在**控制台**打印报告链接和 Token，用户仍可通过上传页提示的 Token 自行打开报告页。

**OCR（扫描件 / 纯图片 PDF）**：当 PDF 无文字层时，会自动用 Tesseract 做 OCR（支持中英混合）。需在本机安装 Tesseract 及**简体中文语言包**：

- **macOS（推荐）**：先 `brew install tesseract`，再在项目根目录执行  
  `./scripts/install_tesseract_chi_sim.sh`  
  会自动下载并安装 `chi_sim.traineddata`。若提示需 sudo，按脚本输出执行即可。
- **macOS（Homebrew 语言包）**：`brew install tesseract-lang`（含多语言，体积较大）。
- **Ubuntu/Debian**：`sudo apt install tesseract-ocr tesseract-ocr-chi-sim`
- **Windows**：从 [Tesseract 官网](https://github.com/UB-Mannheim/tesseract/wiki) 安装，勾选 Chinese - Simplified。

安装后执行 `tesseract --list-langs` 应能看到 `chi_sim` 和 `eng`。未安装 Tesseract 时，扫描件会提示「未能提取到文字」，带文字层的 PDF 不受影响。

**关于 DeepSeek 与 PDF**：当前 DeepSeek 官方 API 文档仅描述文本对话接口，未提供 PDF/图像等多模态输入说明，因此本项目采用「本地解析/OCR → 文本 → DeepSeek」流程。详见 [docs/deepseek-and-pdf.md](./docs/deepseek-and-pdf.md)。

## 运行

在项目根目录 `cv_agentic_reviewer` 下执行（若用 conda 请先 `conda activate cv_agentic_reviewer`）：

```bash
uvicorn backend.main:app --reload
```

浏览器打开：<http://127.0.0.1:8000>

**同局域网其他电脑访问**：若希望同一 WiFi/局域网内的设备也能打开，需绑定到所有网卡再启动：

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

启动后终端会打印**可访问的地址**（本机 + 局域网）。其他设备用局域网地址即可；若使用 `--port 其他端口`，可设置环境变量 `PORT=其他端口` 使打印的地址正确。邮件里的报告链接若需在局域网打开，请将 `.env` 中 `BASE_URL` 设为对应的局域网地址。

- 上传 PDF → 自动解析并调用 Phase 1 分析 → 展示总结、优劣势、建议与项目列表
- 点击某个项目卡片展开 → 自动请求 Phase 2，展示追问链（L1/L2/L3）与 STAR 故事

## API 简述

| 接口 | 说明 |
|------|------|
| `GET /health` | 健康检查 |
| `POST /api/submit` | **V2** 表单：`file`（PDF）、`email`、`position_description`（可选）；返回 `{ token, message }`，后台异步生成报告 |
| `GET /api/report?token=` | 根据 Token 返回 `{ status, report? }`（pending / completed / failed） |
| `GET /report` | 重定向到报告页 `/report.html` |
| `POST /api/parse-pdf` | 上传 PDF，返回 `{ "text": "..." }`（兼容旧版） |
| `POST /api/review` | Body: `{ "text": "简历全文" }`，返回 Phase 1 分析（兼容旧版） |

## 项目结构

```
cv_agentic_reviewer/
├── design.md                 # 产品与架构设计
├── docs/plans/               # 实现计划
├── backend/
│   ├── main.py               # FastAPI 入口与路由
│   ├── requirements.txt
│   ├── schemas/              # Pydantic 模型
│   └── services/             # PDF 解析、Phase1/Phase2 LLM
└── frontend/
    ├── index.html
    ├── styles.css
    └── app.js
```
