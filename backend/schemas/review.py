from pydantic import BaseModel, Field
from typing import List, Optional


class Suggestions(BaseModel):
    keywords: str = ""
    formatting: str = ""
    threshold: str = ""


class ExtractedProject(BaseModel):
    title: str
    original_content: str


class Phase1LLMOutput(BaseModel):
    """LLM 原始输出，与 Prompt 1 的 Output Format 一致"""
    summary: str = ""
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    suggestions: dict = Field(default_factory=dict)  # keywords_density, formatting_check, threshold_check
    extracted_projects: List[ExtractedProject] = Field(default_factory=list, alias="extracted_projects")


class ProjectItem(BaseModel):
    """前端与设计文档中的项目项"""
    id: str
    title: str
    original_text: str
    analysis: Optional[dict] = None  # Phase 2 填入 chain_of_inquiry, star_story


class Phase1Response(BaseModel):
    """API 返回的 Phase 1 结构，与 design 二、数据结构 对齐"""
    summary: str
    strengths: List[str]
    weaknesses: List[str]
    suggestions: Suggestions
    projects: List[ProjectItem]
    work_experiences: List[ProjectItem] = Field(default_factory=list)
