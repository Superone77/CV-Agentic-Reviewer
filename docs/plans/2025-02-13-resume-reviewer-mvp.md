# Resume Reviewer MVP Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 面试者上传简历 PDF，后端解析并调用 LLM 做 Phase 1 全局分析，前端以「左总右分」Dashboard 展示；支持按项目懒加载 Phase 2（追问链 + STAR 故事）。

**Architecture:** FastAPI 后端（PDF 上传、pdfplumber 解析、DeepSeek Phase 1/2）、单页前端（上传 → 结果展示），前后端同仓。Phase 2 按项目 ID 请求，前端点击项目再请求。

**Tech Stack:** Python 3.9+, FastAPI, pdfplumber, httpx（调 DeepSeek API）, 前端原生 HTML/CSS/JS（或轻量 React）。

**Reference:** `cv_agentic_reviewer/design.md`（数据结构与 Prompt 已定）。

---

## Task 1: 项目骨架与依赖

**Files:**
- Create: `cv_agentic_reviewer/backend/requirements.txt`
- Create: `cv_agentic_reviewer/backend/main.py`（空 FastAPI app）
- Create: `cv_agentic_reviewer/backend/.env.example`

**Step 1:** 创建 `requirements.txt`：fastapi, uvicorn, python-multipart, pdfplumber, httpx, pydantic。

**Step 2:** 创建 `main.py`，仅 `app = FastAPI()` 与 `@app.get("/health")` 返回 `{"ok": true}`。

**Step 3:** 创建 `.env.example`，内容：`DEEPSEEK_API_KEY=your_key_here`。

**Step 4:** 运行 `uvicorn backend.main:app --reload`，请求 `GET /health` 应返回 200。

**Step 5:** Commit: "chore: add backend skeleton and deps".

---

## Task 2: PDF 解析服务

**Files:**
- Create: `cv_agentic_reviewer/backend/services/pdf_parser.py`
- Test: `cv_agentic_reviewer/backend/tests/test_pdf_parser.py`（可选，有则跑）

**Step 1:** 实现 `extract_text_from_pdf(file: UploadFile) -> str`：用 pdfplumber 打开上传文件，提取全文并返回；限制 PDF 最大 10MB、最多 50 页；异常时抛出 HTTPException。

**Step 2:** 在 `main.py` 中挂 `POST /api/parse-pdf`，接收 multipart file，返回 `{"text": "..."}`。

**Step 3:** 用 curl 或 Postman 上传一个 PDF，确认返回正文。

**Step 4:** Commit: "feat: PDF upload and text extraction".

---

## Task 3: Phase 1 全局分析（LLM + 结构化输出）

**Files:**
- Create: `cv_agentic_reviewer/backend/services/llm_phase1.py`
- Create: `cv_agentic_reviewer/backend/schemas/review.py`
- Modify: `cv_agentic_reviewer/backend/main.py`

**Step 1:** 在 `schemas/review.py` 中定义 Pydantic 模型：`Phase1Response`（summary, strengths, weaknesses, suggestions, extracted_projects），与 design.md 中 Output Format 一致。

**Step 2:** 在 `llm_phase1.py` 中实现 `run_phase1(resume_text: str) -> Phase1Response`：拼接 design.md 中的 Prompt 1，调用 DeepSeek API（环境变量 `DEEPSEEK_API_KEY`），解析 JSON 并映射到 Pydantic；若 JSON 不合法则重试一次或返回明确错误。

**Step 3:** 在 `main.py` 中挂 `POST /api/review`：body 为 `{"text": "简历全文"}`，内部调 `run_phase1`，返回 Phase1Response 的 JSON（与 design 中「二、数据结构」对齐：summary, strengths, weaknesses, suggestions, projects 列表，每项含 id, title, original_text，无 analysis 占位即可）。

**Step 4:** 用真实简历文本调 `/api/review`，确认返回结构正确。

**Step 5:** Commit: "feat: Phase 1 global analysis with DeepSeek".

---

## Task 4: 前端上传与结果展示（左总右分）

**Files:**
- Create: `cv_agentic_reviewer/frontend/index.html`
- Create: `cv_agentic_reviewer/frontend/styles.css`
- Create: `cv_agentic_reviewer/frontend/app.js`
- Modify: `cv_agentic_reviewer/backend/main.py`（挂静态目录或 SPA 入口）

**Step 1:** `index.html`：顶部标题；上传区（file input + 上传按钮）；结果区初始隐藏，包含：顶部 Summary，左侧栏（优劣势 + 建议），右侧项目列表（卡片，可展开占位）。

**Step 2:** `app.js`：上传 PDF → 调用后端 `POST /api/parse-pdf` 取 text → 再调 `POST /api/review` 取 Phase 1 结果 → 渲染 Summary、左右栏、项目卡片；项目卡片点击时仅展开占位（Phase 2 下一任务接上）。

**Step 3:** FastAPI 挂载静态目录指向 `frontend/`，或配置 CORS 后前端单独打开；确保上传与 API 调用可完成。

**Step 4:** 手动 E2E：上传 PDF → 看到 Summary、优劣势、建议、项目列表。

**Step 5:** Commit: "feat: frontend upload and dashboard layout".

---

## Task 5: Phase 2 按项目深挖 API

**Files:**
- Create: `cv_agentic_reviewer/backend/services/llm_phase2.py`
- Create: `cv_agentic_reviewer/backend/schemas/phase2.py`
- Modify: `cv_agentic_reviewer/backend/main.py`

**Step 1:** `schemas/phase2.py`：定义 `Phase2Response`（chain_of_inquiry: level_1_question, level_2_question, level_3_question；star_story: situation, task, action, result, full_script），与 design Prompt 2 Output 一致。

**Step 2:** `llm_phase2.py`：实现 `run_phase2(project_text: str, extracted_skills: str) -> Phase2Response`，使用 design 中的 Prompt 2，调用 DeepSeek（或后续换 GPT-4o）。

**Step 3:** `main.py` 增加 `POST /api/projects/{project_id}/analyze`，body 为 `{"project_text", "summary"}`（summary 作 context），返回 Phase2Response。

**Step 4:** 前端：项目卡片展开时若未加载则请求该 API，展示追问链（L1/L2/L3 可分级展示）和 STAR 故事 Tab。

**Step 5:** Commit: "feat: Phase 2 deep dive per project and UI".

---

## Task 6: 联调与文档

**Files:**
- Create: `cv_agentic_reviewer/README.md`
- Modify: `cv_agentic_reviewer/backend/main.py`（如有 CORS/静态目录未完善则补全）

**Step 1:** README：项目简介、如何配置 `DEEPSEEK_API_KEY`、如何运行 backend（uvicorn）、如何打开 frontend、API 简要说明。

**Step 2:** 全流程自测：上传 PDF → Phase 1 → 点击项目 → Phase 2 加载 → 展示追问链与 STAR。

**Step 3:** Commit: "docs: README and final E2E check".

---

## Execution Note

- 先执行 Task 1–4，即可得到「上传 PDF → 左总右分展示 Phase 1」的可用 MVP。
- Task 5 完成后为完整 MVP（含 Phase 2 懒加载）。
- Task 6 收尾。
