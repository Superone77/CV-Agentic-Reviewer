import json
import re
import httpx
from backend.config import get_deepseek_api_key
from backend.schemas.review import (
    Phase1LLMOutput,
    Phase1Response,
    Suggestions,
    ProjectItem,
    ExtractedProject,
)

DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

PROMPT_TEMPLATE = """# Role
你是一个资深的技术招聘专家（Tech Hiring Manager）。

# Input
Candidate Resume Content:
{resume_text}

# Task
请对该简历进行深度分析，并以 JSON 格式输出。

# Requirements
1. **Summary**: 简练的画像总结（30字以内）。
2. **Strengths**: 3个核心优势。
3. **Weaknesses**: 3个核心劣势（直击痛点，如技术栈过时、描述空洞）。
4. **Suggestions**: 针对关键词密度、格式、硬性门槛的改进建议。
5. **Project Extraction**: 识别简历中的项目经历，提取项目标题和对应的原始描述文本。**按时间倒序排列（最新的在最前）**。
6. **Work Experience Extraction**: 识别简历中的工作经历（每段任职：公司+职位+时间+职责描述），提取每段工作的标题和该段对应的原始描述文本。**按时间倒序排列（最近的在最前）**。

# Output Format (JSON)
只输出一个 JSON 对象，不要 markdown 代码块包裹，不要其他文字。
{{
  "summary": "string",
  "strengths": ["string"],
  "weaknesses": ["string"],
  "suggestions": {{
    "keywords_density": "string",
    "formatting_check": "string",
    "threshold_check": "string"
  }},
  "extracted_projects": [
    {{ "title": "Project Name", "original_content": "Full text description..." }}
  ],
  "extracted_work_experiences": [
    {{ "title": "Company - Role", "original_content": "Full description of this job..." }}
  ]
}}
"""


def _extract_json(text: str) -> dict:
    """从模型输出中提取 JSON，允许被 markdown 代码块包裹"""
    text = text.strip()
    # 去掉可能的 ```json ... ```
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        text = m.group(1).strip()
    return json.loads(text)


def run_phase1(resume_text: str) -> Phase1Response:
    api_key = get_deepseek_api_key()

    prompt = PROMPT_TEMPLATE.format(resume_text=resume_text[:12000])  # 限制长度防超 token

    with httpx.Client(timeout=120.0) as client:
        resp = client.post(
            DEEPSEEK_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
    try:
        raw = _extract_json(content)
    except json.JSONDecodeError:
        raise ValueError("LLM 返回的不是合法 JSON，请重试")

    # 兼容字段名
    sug = raw.get("suggestions") or {}
    suggestions = Suggestions(
        keywords=sug.get("keywords_density") or sug.get("keywords") or "",
        formatting=sug.get("formatting_check") or sug.get("formatting") or "",
        threshold=sug.get("threshold_check") or sug.get("threshold") or "",
    )
    def _to_items(raw_list: list, prefix: str) -> list:
        out = []
        for i, p in enumerate(raw_list or []):
            if isinstance(p, dict):
                out.append(ProjectItem(
                    id=f"{prefix}{i+1}",
                    title=p.get("title") or "未命名",
                    original_text=p.get("original_content") or p.get("original_text") or "",
                    analysis=None,
                ))
            elif isinstance(p, ExtractedProject):
                out.append(ProjectItem(
                    id=f"{prefix}{i+1}",
                    title=p.title,
                    original_text=p.original_content,
                    analysis=None,
                ))
        return out

    projects = _to_items(raw.get("extracted_projects"), "p")
    work_experiences = _to_items(raw.get("extracted_work_experiences"), "w")

    return Phase1Response(
        summary=raw.get("summary") or "",
        strengths=raw.get("strengths") or [],
        weaknesses=raw.get("weaknesses") or [],
        suggestions=suggestions,
        projects=projects,
        work_experiences=work_experiences,
    )
