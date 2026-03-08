import json
import re
import httpx
from backend.config import get_deepseek_api_key
from backend.schemas.phase2 import Phase2Response, ChainOfInquiry, StarStory

DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

PROMPT_TEMPLATE = """# Role
你同时扮演两个
1. **The Aggressive Interviewer (Tech Lead)**: 善于通过压力面试发现候选人的漏洞。
2. **The Story Coach**: 善于帮助候选人梳理 STAR 法则故事。

# Input
Target Project:
{project_text}

Candidate Technical Stack (Context):
{extracted_skills}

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
只输出一个 JSON 对象，不要 markdown 代码块包裹，不要其他文字。
{{
  "chain_of_inquiry": {{
    "level_1_question": "string",
    "level_2_question": "string",
    "level_3_question": "string"
  }},
  "star_story": {{
    "situation": "string",
    "task": "string",
    "action": "string",
    "result": "string",
    "full_script": "Combined narrative string..."
  }}
}}
"""


def _extract_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        text = m.group(1).strip()
    return json.loads(text)


def run_phase2(project_text: str, extracted_skills: str) -> Phase2Response:
    api_key = get_deepseek_api_key()

    prompt = PROMPT_TEMPLATE.format(
        project_text=project_text[:6000],
        extracted_skills=(extracted_skills or "")[:2000],
    )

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
                "temperature": 0.4,
            },
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]

    try:
        raw = _extract_json(content)
    except json.JSONDecodeError:
        raise ValueError("LLM 返回的不是合法 JSON，请重试")

    coi = raw.get("chain_of_inquiry") or {}
    star = raw.get("star_story") or {}
    if isinstance(star, str):
        star = {"full_script": star}

    return Phase2Response(
        chain_of_inquiry=ChainOfInquiry(
            level_1_question=coi.get("level_1_question") or coi.get("level_1") or "",
            level_2_question=coi.get("level_2_question") or coi.get("level_2") or "",
            level_3_question=coi.get("level_3_question") or coi.get("level_3") or "",
        ),
        star_story=StarStory(
            situation=star.get("situation", ""),
            task=star.get("task", ""),
            action=star.get("action", ""),
            result=star.get("result", ""),
            full_script=star.get("full_script", ""),
        ),
    )
