# 简历面试助手 V2 设计文档（PaperReview 风格）

> 参考 `reference/` 目录下 PaperReview.ai 的提交页、邮件样式、报告页。具体版式与字数以该参考为准。本文档描述产品流程、报告结构、与 LLM 的交互设计，供 Review 后进入开发。

---

## 〇、参考页面解析摘要（已对照 PDF 提取）

以下为从 `reference/` 三份 PDF 中解析出的关键信息，用于约束实现。

### 提交页（Submit Paper）

- **顶部**：产品名 / 站点导航（Upload Paper | View Review | Tech Overview）/ By Stanford ML Group。
- **How it works**：三步说明——1 Upload & Submit，2 Get Notified，3 View Review。
- **表单**：
  - **Paper PDF ***（必填）："Choose PDF file or drag and drop"，**Max 10MB，First 15 pages analyzed**。
  - **Email Address ***（必填）：占位符如 your.email@university.edu。
  - **Target Venue (Optional)**：下拉选择会议/期刊（简历场景对应「期望投递岗位」可选）。
- **按钮**：Submit for Review。
- **页脚**：免责声明（AI 生成、供参考）、联系邮箱。
- **说明**：提交页本身不展示 Token；Token 在**提交成功后**的 success 页展示，或通过邮件提供。

### 邮件（Your Paper Review is Ready）

- **Subject**：`Your Paper Review is Ready - [论文/简历标题]`。
- **正文**：Logo/品牌、「REVIEW COMPLETE」、主标题「Your Paper Review is Ready!」、文档标题、**「View Your Review」主按钮（链接到报告页）**、**「Alternative access: Visit https://.../review and enter your token manually.」**、**「Your Access Token: [完整 Token 字符串]」**、AI 免责声明、联系邮箱。
- **要点**：邮件内同时提供「点击链接」与「手动输入 Token」两种入口，且**明文展示 Token** 便于用户保存。

### 报告页（View Review）

- **顶部**：同提交页导航；**标题区**：文档标题 + 可选副标题（如提交时间/目标岗位）。
- **左侧目录 + 右侧长文**，目录项与下述 6 大模块一致。
- **Summary**：**一段**完整段落，参考约 150–200 词，概括整体画像。
- **Strengths**：**分主题**呈现，参考为 4 类——Technical novelty and innovation / Experimental rigor and validation / Clarity of presentation / Significance of contributions；每类下多条 bullet，每条 1–3 句。
- **Weaknesses**：**分主题**呈现，参考为 4 类——Technical limitations or concerns / Experimental gaps or methodological issues / Clarity or presentation issues / Missing related work or comparisons；每类下多条 bullet。
- **Detailed Comments**：**分小节**长文，参考为——Technical soundness evaluation / Experimental evaluation assessment / Comparison with related work / Discussion of broader impact and significance；每节多段或 bullet，总篇幅较长。
- **Questions for Authors**：**单一编号列表**（1. 2. 3. …），参考为 **7 个问题**，无子分组；每题 1–2 句。
- **Overall Assessment**：首行可为 **Estimated Score: x.x/10**（可选），随后**多段**总结与建议。
- **页脚**：可选「We Value Your Feedback」——有用程度、是否有严重错误、是否具可操作性、可选文字反馈；以及 AI 免责与联系方式。

---

## 一、产品流程总览

### 1.1 两页分离

| 页面 | 用途 | 入口 |
|------|------|------|
| **上传页** | 上传简历、填写邮箱、可选填写期望岗位描述；提交后仅返回 Token，提示用户保存 | 站点根路径 `/` |
| **报告页** | 通过链接（带 Token）查看完整分析报告；左侧目录、右侧内容区 | `/report?token=xxx` 或 `/report/xxx` |

用户**不**在上传页等待分析结果；分析在后台异步执行，完成后通过邮件中的链接进入报告页。

### 1.2 上传页交互

- **页面元素**（对齐参考）：
  - 顶部产品名与导航（如：上传简历 | 查看报告）。
  - **How it works** 三步：1 上传并提交，2 收到邮件通知，3 打开链接查看报告。
  - 表单：简历 PDF（必填，**Max 10MB，仅分析前 15 页**）、邮箱（必填）、期望投递岗位/描述（可选，可下拉或文本框）。
  - 提交按钮、页脚免责与联系方式。
- **提交后**：
  - 服务端校验邮箱与 PDF，生成唯一 **Token**，将任务入队或落库，**跳转或展示成功页**（非停留在表单）。
  - **成功页**：提交成功 + **请保存您的 Token：`xxx`**（可复制）+ 说明「分析在后台进行，完成后将向您的邮箱发送报告链接」。
  - 不在当前页轮询或展示报告内容。

### 1.3 邮件与报告入口

- 后台任务在**分析完成**后，向用户提交的邮箱发送一封「您的简历报告已就绪」邮件。
- 邮件样式与文案参考：`reference/Your Paper Review is Ready .pdf`。
  - **Subject**：`您的简历报告已就绪` 或 `Your Resume Review is Ready`（可带简历/岗位摘要）。
  - **正文**：品牌区、主标题「您的报告已就绪」、**「查看报告」主按钮**（链接到 `{站点}/report?token={Token}`）、**「备用方式：访问 {站点}/report 并手动输入您的 Token。」**、**「您的 Access Token：{Token 明文」**、AI 免责声明、联系方式。
- 用户可通过「点击链接」或「访问报告页并输入 Token」两种方式进入报告页。

### 1.4 报告页

- 仅凭 **Token** 访问；无登录态。
- 布局参考：`reference/Stanford Agentic Reviewer - View Review.pdf`。
  - **左侧**：固定目录（锚点导航），对应下文「报告模块结构」中各节。
  - **右侧**：长文内容，按目录分块展示。
- 若 Token 无效或报告未生成完成，显示友好错误（如「报告不存在或仍在生成中」）。

---

## 二、报告模块结构（与 PaperReview 对齐）

报告内容按以下 6 个模块组织，**各部分的篇幅、结构与字数需与 reference 下 PaperReview 报告页对齐**（已解析结果见「〇、参考页面解析摘要」）。

| 序号 | 模块（英文/前端展示） | 说明 | 结构/字数要求（依参考） |
|------|------------------------|------|------------------------|
| 1 | **Summary** | 候选人画像总结 | **一段**完整段落，约 150–200 词量级（与参考 Summary 段长一致） |
| 2 | **Strengths** | 优势 | **分主题**：参考为 4 类（如技术深度/项目经验/表达与结构/与岗位匹配度），每类下多条 bullet，每条 1–3 句 |
| 3 | **Weaknesses** | 劣势 | **分主题**：参考为 4 类（如技术或经验缺口/描述与数据支撑/格式与呈现/缺失对比或背景），每类下多条 bullet |
| 4 | **Detailed comments** | 针对简历的详细点评 | **分小节**：参考为多节（如技术/经历评价、与岗位对比、改进建议、 broader impact 等），每节多段或 bullet，总篇幅与参考相当 |
| 5 | **Questions** | 针对**每个**项目/工作经历生成的面试问题 | 按项目/工作经历**分组**；**每组内为单一编号列表**（1. 2. 3. …），**每段经历 5–8 题**（参考整篇为 7 题，简历按段拆分故每段 5–8） |
| 6 | **Overall assessment** | 总体评价与建议 | 首行可选 **「匹配度/建议评分：x/10」**，随后**多段**总结与建议，篇幅与参考 Overall assessment 一致 |

说明：

- **Strengths / Weaknesses**：采用**分类 + bullet** 结构，便于与 PaperReview 版式一致；分类名称可根据简历场景微调（如「技术深度」「项目经验」「表达与结构」「与目标岗位匹配度」等）。
- **Detailed comments**：采用**多小节**（每节有小标题 + 段落或 bullet），而非单一大段。
- **Questions**：每个项目/工作经历一组；组内为**编号列表**，不再按 L1/L2/L3 子分组（可与参考「Questions for Authors」一致）；每题 1–2 句，深度与参考相当。
- **报告页脚**（可选）：可增加「我们重视您的反馈」——有用程度、是否有严重错误、是否具可操作性、可选文字反馈；以及 AI 免责与联系方式。
- 实现与验收时以 `reference/Stanford Agentic Reviewer - View Review.pdf` 及已导出的 `reference/Stanford Agentic Reviewer - View Review.txt` 为对照。

---

## 三、后台任务与数据流

### 3.1 提交时

1. 接收：邮箱、PDF 文件、可选「期望岗位描述」。
2. 校验邮箱格式与 PDF 解析是否成功；失败则 4xx + 明确错误信息。
3. 生成 Token（UUID 或等价的不可预测字符串），保证唯一。
4. 持久化：Token、邮箱、解析后的简历全文、可选岗位描述、状态（如 `pending`）、创建时间。
5. 将「Token」放入异步任务队列（或直接 spawn 后台任务），立即返回 `{ "token": "xxx", "message": "请保存 Token，报告就绪后将发邮件" }`。

### 3.2 后台分析任务（异步）

1. 根据 Token 取出简历全文与可选岗位描述。
2. 执行「四、LLM 交互设计」中的多步 / Few-shot 流程，生成完整报告 JSON。
3. 将报告与 Token 关联存储（如 DB 或 KV）；状态置为 `completed`（若失败则 `failed`，可选重试策略）。
4. 若状态为 `completed`，调用邮件服务，发送「报告就绪」邮件，内含报告链接（带 Token）。

### 3.3 报告页访问

1. 请求带 Token（Query 或 Path）。
2. 后端根据 Token 查询报告；若存在且已完成则返回报告 JSON（或服务端渲染好的片段）；否则返回 404 或「未就绪」提示。
3. 前端按「报告模块结构」渲染左侧目录与右侧内容。

---

## 四、LLM 交互设计：Few-shot 与多步调用

### 4.1 设计原则

- **不追求单次提示词解决所有内容**；改为多步、分模块调用，便于控制每段篇幅与质量。
- **Few-shot**：在系统提示或用户提示中提供 1–2 个「示例输出」（从 reference 或自建高质量样本中抽取），约束格式与长度。
- **后台执行**：不关心时延，可顺序执行多轮 LLM 调用；必要时对「每个项目/工作经历」的 Questions 单独一轮调用，保证 5–8 题。

### 4.2 建议的多步流程（可调）

| 步骤 | 目标 | 输入 | 输出 | 说明 |
|------|------|------|------|------|
| Step 1 | 提取结构 | 简历全文 | 项目列表 + 工作经历列表（标题 + 原文片段） | 与现有 Phase 1 提取类似，仅做结构化抽取 |
| Step 2 | Summary | 简历全文 + 可选岗位描述 | 一段 Summary 文本 | 带 Few-shot，约 150–200 词量级 |
| Step 3 | Strengths / Weaknesses | 简历全文 + 可选岗位描述 | 分主题的 strengths[]、weaknesses[]（每类下多条 bullet） | 各 3–4 个 category，每类下 2–4 条，结构与参考一致 |
| Step 4 | Detailed comments | 简历全文 + 已生成 Summary/Strengths/Weaknesses | 多小节（heading + content） | 3–4 小节，每节多段或 bullet，总篇幅与参考对齐 |
| Step 5 | Questions（按项目/工作经历） | 单个项目/工作经历原文 + 简历摘要 | 该段经历的 **5–8 个**面试问题（单一编号列表） | 单次或分两轮生成，保证数量与深度 |
| Step 6 | Overall assessment | 简历全文 + 上述所有已生成内容 | 可选分数 + 多段 Overall assessment | Few-shot 约束长度与语气 |

每一步的 **Prompt 设计**需在实现时写入代码或配置，并在提示中引用「与 reference 中某节字数/格式一致」的说明；Few-shot 示例可从 reference 导出或人工撰写后固化。

### 4.3 输出协议（后端与前端）

报告 JSON 与 6 大模块及参考结构对齐，例如：

```json
{
  "summary": "string",
  "strengths": [
    { "category": "技术深度", "items": ["bullet1", "bullet2", ...] },
    { "category": "项目经验", "items": ["..."] }
  ],
  "weaknesses": [
    { "category": "技术或经验缺口", "items": ["..."] }
  ],
  "detailed_comments": [
    { "heading": "技术/经历评价", "content": "段落或 bullet 文本..." },
    { "heading": "与目标岗位对比", "content": "..." }
  ],
  "questions": [
    { "item_id": "p1", "item_title": "项目名", "questions": ["q1", "q2", "q3", "q4", "q5", ...] },
    { "item_id": "w1", "item_title": "公司 - 岗位", "questions": ["q1", "q2", ...] }
  ],
  "overall_assessment": "string",
  "overall_score": 6.1
}
```

- **strengths / weaknesses**：数组元素为 `{ category, items[] }`，便于前端渲染「小标题 + bullet 列表」。
- **detailed_comments**：数组元素为 `{ heading, content }`，便于渲染多小节。
- **questions**：每个 item 的 `questions` 数组长度为 5–8；组内为单一编号列表（无 L1/L2/L3 子分组）。
- **overall_assessment**：多段文本；**overall_score** 可选（如 6.1 表示 6.1/10）。
- 前端报告页按此结构渲染「左侧目录 + 右侧 6 块内容」；可选增加页脚反馈区。

---

## 五、参考文件与验收

| 参考文件 | 用途 |
|----------|------|
| `reference/Stanford Agentic Reviewer - Submit Paper.pdf` | 上传页布局、How it works 三步、表单项（PDF 10MB/前 15 页、邮箱、可选 Target Venue）、提交按钮与页脚 |
| `reference/Your Paper Review is Ready .pdf` | 邮件 Subject/正文版式、View Your Review 按钮、「Alternative access」文案、Token 明文展示、免责与联系 |
| `reference/Stanford Agentic Reviewer - View Review.pdf` | 报告页左目录 + 右内容、6 大模块的**分主题/分小节**结构与字数 |

项目内已从上述 PDF 导出文本：`reference/*.txt`（如 `Stanford Agentic Reviewer - View Review.txt`），实现与验收时可对照 .txt 核对段落标题、bullet 数量与篇幅。

---

## 六、与现有实现的衔接

- **保留**：PDF 解析（pdfplumber）、邮箱校验、Token 生成与存储、异步任务框架、邮件发送能力（需新增或接入）。
- **调整**：  
  - 上传页仅做上传 + 表单 + 返回 Token，不再同步调 Phase 1/2。  
  - 报告页为新路由，仅根据 Token 拉取报告并渲染 6 大模块。  
  - LLM 部分改为多步 + Few-shot，Questions 按项目/工作经历生成且每段 5–8 题。  
- **新增**：邮件模板（含报告链接）、报告存储（Token → 报告 JSON）、报告页前端（左 TOC + 右 6 块）。

---

## 七、待你 Review 的要点

1. **两页 + Token + 邮件 + 报告链接** 的流程（含成功页展示 Token、邮件内链接 + 备用入口 + Token 明文）是否符合预期？  
2. **报告 6 大模块** 采用参考的**分主题 Strengths/Weaknesses、分小节 Detailed comments、编号列表 Questions（每段 5–8 题）、可选分数 + 多段 Overall assessment** 是否同意？  
3. **上传页** 限制为 PDF 10MB / 前 15 页、以及「How it works」三步说明，是否与产品定位一致？  
4. **多步 LLM + Few-shot** 的拆分（Step 1–6）及输出 JSON 结构（含 category/heading）是否需要再调？  
5. 报告页脚**可选**「我们重视您的反馈」是否保留为后续迭代？

**本次根据 reference 三份 PDF 解析结果已做的设计调整**：新增「〇、参考页面解析摘要」；上传页增加成功页与 10MB/15 页限制；邮件增加备用入口与 Token 明文；报告结构改为 Strengths/Weaknesses 分主题、Detailed comments 分小节、Questions 单一编号列表 5–8 题/段、Overall 可选分数；输出 JSON 增加 category/heading 结构；参考文件表补充 .txt 导出说明。

你 Review 通过后，我将按此文档制定实现计划并开始开发。
