> **V2 设计（PaperReview 风格）**：双页面、Token、邮件通知、报告左目录右内容、多步/Few-shot LLM，见 [docs/design-v2-paperreview-style.md](docs/design-v2-paperreview-style.md)。以下为原始 MVP 设计，供参考。

---

一、 技术架构逻辑 (The Workflow)
Phase 1: 全局扫描 (Global Scan) -> 对应功能 1, 2, 3, 4
输入： 简历全文 (Text)。

动作： LLM 扮演“招聘委员会主席”。

输出： 一个 JSON 对象，包含总结、优劣势、建议，以及结构化提取出的“项目列表”。

关键点： 这一步必须把简历里的 Project A, Project B 单独提取出来，为 Phase 2 做准备。

Phase 2: 定点爆破 (Deep Dive) -> 对应功能 5, 6
输入： 具体的某一个项目文本 (Project Text) + 简历摘要。

动作：

LLM 1 (Interviewer): 生成 L1-L3 追问链。

LLM 2 (Coach): 生成 STAR 故事。

触发机制： 可以在前端“懒加载”（用户点哪个项目生成哪个），或者后台异步队列一次性生成完。

二、 数据结构设计 (JSON Schema)
这是后端与前端交互的核心协议。

JSON
{
  "summary": "候选人拥有5年Java经验...",
  "strengths": ["高并发实战经验丰富", "...", "..."],
  "weaknesses": ["云原生技术栈缺失", "项目描述缺乏数据支撑"],
  "suggestions": {
    "keywords": "建议补充 Docker, K8s",
    "formatting": "PDF 解析正常，建议统一时间格式",
    "threshold": "学历符合，但跳槽频率略高"
  },
  "projects": [
    {
      "id": "p1",
      "title": "电商重构项目",
      "original_text": "负责订单中心重构，使用 Spring Boot...",
      "analysis": { // Phase 2 生成的内容
        "chain_of_inquiry": {
           "level_1": "请简述...",
           "level_2": "为什么选 RabbitMQ...",
           "level_3": "如果主从延迟..."
        },
        "star_story": "在电商重构项目中(S)，面对旧系统卡顿(T)..."
      }
    }
  ]
}
三、 核心 Prompt 设计 (这是 MVP 的灵魂)
你需要两个核心 Prompt。

Prompt 1: 全局分析师 (对应功能 1-4)
目标：宏观分析，并拆解项目。

Markdown
# Role
你是一个资深的技术招聘专家（Tech Hiring Manager）。

# Input
Candidate Resume Content: {resume_text}

# Task
请对该简历进行深度分析，并以 JSON 格式输出。

# Requirements
1. **Summary**: 简练的画像总结（30字以内）。
2. **Strengths**: 3个核心优势。
3. **Weaknesses**: 3个核心劣势（直击痛点，如技术栈过时、描述空洞）。
4. **Suggestions**: 针对关键词密度、格式、硬性门槛的改进建议。
5. **Project Extraction**: 识别简历中的项目经历，提取项目标题和对应的原始描述文本。

# Output Format (JSON)
{
  "summary": "string",
  "strengths": ["string"],
  "weaknesses": ["string"],
  "suggestions": {
    "keywords_density": "string",
    "formatting_check": "string",
    "threshold_check": "string"
  },
  "extracted_projects": [
    {
      "title": "Project Name",
      "original_content": "Full text description of this project..."
    }
  ]
}
Prompt 2: 追问链与故事教练 (对应功能 5-6)
目标：针对特定项目进行深挖。这是你产品的核心壁垒。

Markdown
# Role
你同时扮演两个角色：
1. **The Aggressive Interviewer (Tech Lead)**: 善于通过压力面试发现候选人的漏洞。
2. **The Story Coach**: 善于帮助候选人梳理 STAR 法则故事。

# Input
Target Project: {project_text}
Candidate Technical Stack (Context): {extracted_skills}

# Task 1: Generate Chain of Inquiry (追问链)
针对该项目，生成 3 个层级的面试题：
- **Level 1 (Basic)**: 考察架构理解。
- **Level 2 (Challenge)**: 考察技术选型理由（Why X not Y?）和并发/性能挑战。
- **Level 3 (Extreme)**: 考察极端场景下的故障处理（如脑裂、雪崩、数据一致性）。
*注意：问题必须基于项目里提到的具体技术（如 Redis, MySQL, Kafka 等）进行生成，不要问通用八股文。*

# Task 2: Generate STAR Story (故事教练)
将该项目改写为一个第一人称的 STAR 故事：
- **S (Situation)**: 项目背景及痛点。
- **T (Task)**: 你的核心职责。
- **A (Action)**: 你具体做了什么技术决策？解决了什么难点？(这是重点)
- **R (Result)**: 最终的量化成果。

# Output Format (JSON)
{
  "chain_of_inquiry": {
    "level_1_question": "string",
    "level_2_question": "string",
    "level_3_question": "string"
  },
  "star_story": {
    "situation": "string",
    "task": "string",
    "action": "string",
    "result": "string",
    "full_script": "Combined narrative string..."
  }
}
四、 MVP 界面与交互流 (UI/UX)
为了让这 6 个功能看起来不乱，建议使用 “左总右分” 的布局：

Dashboard (首页):

顶部：Summary (功能1)

左侧栏：优劣势分析 (功能2,3) & 建议 (功能4)。

右侧主区域：项目经历列表。

交互亮点 (功能 5 & 6 的展现):

用户在右侧点击某个项目卡片（例如“高并发电商系统”）。

卡片展开（Accordion 效果）：

Tab 1: 备战演练 (追问链)

显示 Level 1 问题。

点击“我看完了” -> 显示 Level 2。

点击“挑战一下” -> 显示 Level 3。

Tab 2: 故事剧本 (面试教练)

显示优化后的 STAR 剧本。

Tip: 可以高亮具体的动词和数字，提示用户背诵时重读。

五、 开发建议 (MVP 快速启动)
PDF 解析库： 推荐用 pdfplumber (Python)，它对布局的理解比 PyPDF2 更好，能更准确地提取出项目段落。

Model 选型：

Phase 1 (全局分析): 可以用 gpt-3.5-turbo 或 DeepSeek-V3 (便宜，速度快)。

Phase 2 (深挖): 强烈建议用 gpt-4o 或 Claude-3.5-Sonnet。因为生成“有逻辑的追问链”需要很强的推理能力，弱模型生成的追问会很傻（比如问“你为什么用 Java？”）。

冷启动策略：

MVP 阶段不需要做复杂的后台账号系统，直接做一个无需登录的 Demo 页（限制每人每天 3 次），快速收集用户反馈，看他们是否觉得“追问链”真的有用。

这个方案既满足了你对 1-6 功能的需求，又在工程上拆解了复杂度。你觉得这个“两阶段”的逻辑合理吗？