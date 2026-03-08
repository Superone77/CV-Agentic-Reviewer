"""V2 多步 LLM 流水线：生成 PaperReview 风格报告（分主题、分小节、5-8 题/段）。"""
import json
import re
import httpx
from backend.config import get_deepseek_api_key
from backend.schemas.review import Phase1Response
from backend.schemas.report_v2 import (
    ReportV2,
    CategoryItems,
    CommentSection,
    QuestionGroup,
)
from backend.services.llm_phase1 import run_phase1

DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"


def _call_llm(prompt: str, temperature: float = 0.3, max_tokens: int = 4096) -> str:
    api_key = get_deepseek_api_key()
    with httpx.Client(timeout=120.0) as client:
        resp = client.post(
            DEEPSEEK_API_URL,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


def _extract_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        text = m.group(1).strip()
    return json.loads(text)


def _step2_summary(resume_text: str, position_description: str) -> str:
    prompt = f"""你是一位资深技术招聘专家。请根据以下简历内容，写一段候选人画像总结（Summary）。
要求：一段完整段落，约 150-200 字，概括候选人的技术栈、经验年限、核心优势与定位。
{f'目标岗位或期望方向：{position_description[:500]}' if position_description else ''}

简历内容：
{resume_text[:8000]}

只输出这一段总结文本，不要 JSON，不要标题。"""
    return _call_llm(prompt).strip() or ""


def _step3_strengths_weaknesses(resume_text: str, position_description: str) -> tuple[list, list]:
    prompt = f"""你是一位资深技术招聘专家。请对以下简历做优势与劣势分析，以 JSON 格式输出。
要求：
- strengths: 3-4 个分类（category），每类下列 2-4 条（items）。分类示例：技术深度、项目经验、表达与结构、与目标岗位匹配度。
- weaknesses: 3-4 个分类，每类下 2-4 条。分类示例：技术或经验缺口、描述与数据支撑、格式与呈现、缺失对比或背景。
{f'目标岗位：{position_description[:300]}' if position_description else ''}

简历内容：
{resume_text[:8000]}

只输出一个 JSON 对象，不要 markdown 代码块：
{{"strengths": [{{"category": "分类名", "items": ["条1", "条2"]}}], "weaknesses": [{{"category": "分类名", "items": ["条1"]}}]}}"""
    content = _call_llm(prompt)
    try:
        raw = _extract_json(content)
    except json.JSONDecodeError:
        return [CategoryItems(category="优势", items=[])], [CategoryItems(category="劣势", items=[])]
    strengths = [CategoryItems(category=x.get("category", ""), items=x.get("items") or []) for x in raw.get("strengths") or []]
    weaknesses = [CategoryItems(category=x.get("category", ""), items=x.get("items") or []) for x in raw.get("weaknesses") or []]
    return strengths, weaknesses


def _step4_detailed_comments(resume_text: str, summary: str, strengths_weak: str) -> list:
    prompt = f"""你是一位资深技术招聘专家。请对以下简历写详细点评（Detailed comments），分 3-4 个小节，每节有小标题和内容。
要求：小节可以是「技术/经历评价」「与目标岗位对比」「改进建议」「整体印象」等；每节内容为多段或 bullet，总篇幅约 300-500 字。

已有总结与优劣势（供参考）：
{summary[:500]}
{strengths_weak[:500]}

简历内容：
{resume_text[:6000]}

只输出一个 JSON 数组，每个元素 {{"heading": "小节标题", "content": "该节正文（可多段）"}}：
[{{"heading": "...", "content": "..."}}]"""
    content = _call_llm(prompt)
    try:
        raw = _extract_json(content)
        if isinstance(raw, list):
            return [CommentSection(heading=x.get("heading", ""), content=x.get("content", "")) for x in raw]
        return []
    except json.JSONDecodeError:
        return [CommentSection(heading="详细点评", content="（生成失败，请重试）")]


def _step5_questions_for_item(item_title: str, item_text: str, summary: str) -> list[str]:
    prompt = f"""你是一位技术面试官。针对以下简历中的这一段经历，生成 5-8 个面试问题。
要求：问题基于该经历中提到的具体技术或业务，不要泛泛的八股题；难度从基础到深入都有；单一编号列表即可。

候选人整体背景（摘要）：{summary[:400]}

经历标题：{item_title}
经历描述：
{item_text[:2000]}

只输出一个 JSON 数组，每个元素为一个问题字符串：["问题1", "问题2", ...]"""
    content = _call_llm(prompt)
    try:
        raw = _extract_json(content)
        if isinstance(raw, list):
            qs = [str(q).strip() for q in raw if q]
            return qs[:8] if len(qs) > 8 else (qs if len(qs) >= 5 else qs + [f"请深入说明：{item_title} 中的技术选型与权衡。"] * (5 - len(qs)))
        return []
    except json.JSONDecodeError:
        return ["请简述该经历的核心职责与成果。", "你在该经历中遇到的最大技术挑战是什么？", "你如何评估该经历的成果？"]


def _step6_overall_assessment(resume_text: str, summary: str, report_snippet: str) -> tuple[str, float | None]:
    prompt = f"""你是一位资深技术招聘专家。请对以下简历写总体评价（Overall assessment）。
要求：多段文字，总结候选人匹配度与建议；首行可给出匹配度评分（0-10 分，如 6.5），格式为「匹配度评分：6.5/10」，然后换行写多段评价。总篇幅约 150-250 字。

简历摘要与报告片段（供参考）：
{summary[:400]}
{report_snippet[:600]}

简历内容（节选）：
{resume_text[:4000]}

只输出总体评价正文（可包含首行「匹配度评分：x/10」），不要 JSON。"""
    content = _call_llm(prompt).strip()
    score = None
    if "匹配度评分：" in content or "评分：" in content:
        import re as re_mod
        m = re_mod.search(r"[\d.]+(?=\s*/\s*10)", content)
        if m:
            try:
                score = float(m.group(0))
            except ValueError:
                pass
    return content or "（暂无总体评价）", score


def run_pipeline_v2(resume_text: str, position_description: str = "") -> ReportV2:
    """执行多步流水线，生成 V2 报告。"""
    # Step 1: 提取项目与工作经历
    phase1 = run_phase1(resume_text)
    projects = phase1.projects
    work_experiences = phase1.work_experiences
    summary_short = phase1.summary

    # Step 2: 长 Summary
    summary = _step2_summary(resume_text, position_description)
    if not summary:
        summary = summary_short

    # Step 3: Strengths / Weaknesses 分主题
    strengths, weaknesses = _step3_strengths_weaknesses(resume_text, position_description)
    if not strengths and phase1.strengths:
        strengths = [CategoryItems(category="优势", items=phase1.strengths)]
    if not weaknesses and phase1.weaknesses:
        weaknesses = [CategoryItems(category="劣势", items=phase1.weaknesses)]

    # Step 4: Detailed comments
    sw_str = "Strengths: " + ", ".join(c.category for c in strengths) + "; Weaknesses: " + ", ".join(c.category for c in weaknesses)
    detailed_comments = _step4_detailed_comments(resume_text, summary, sw_str)

    # Step 5: Questions  per item (5-8 each)，顺序与 Phase1 一致（已要求提取时按时间倒序，最新在最前）
    all_items = [("p", p) for p in projects] + [("w", w) for w in work_experiences]
    question_groups = []
    for prefix, item in all_items:
        qs = _step5_questions_for_item(item.title, item.original_text, summary)
        question_groups.append(QuestionGroup(item_id=item.id, item_title=item.title, questions=qs))

    # Step 6: Overall assessment
    report_snippet = f"Strengths: {len(strengths)} categories; Weaknesses: {len(weaknesses)} categories; Questions: {len(question_groups)} groups."
    overall_assessment, overall_score = _step6_overall_assessment(resume_text, summary, report_snippet)

    return ReportV2(
        summary=summary,
        strengths=strengths,
        weaknesses=weaknesses,
        detailed_comments=detailed_comments,
        questions=question_groups,
        overall_assessment=overall_assessment,
        overall_score=overall_score,
    )
