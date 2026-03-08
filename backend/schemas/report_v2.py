"""V2 报告结构（PaperReview 风格）：分主题 Strengths/Weaknesses、分小节 Detailed comments、5-8 题/段。"""
from pydantic import BaseModel, Field
from typing import List, Optional


class CategoryItems(BaseModel):
    category: str
    items: List[str] = Field(default_factory=list)


class CommentSection(BaseModel):
    heading: str
    content: str


class QuestionGroup(BaseModel):
    item_id: str
    item_title: str
    questions: List[str] = Field(default_factory=list)  # 5-8 per group


class ReportV2(BaseModel):
    summary: str = ""
    strengths: List[CategoryItems] = Field(default_factory=list)
    weaknesses: List[CategoryItems] = Field(default_factory=list)
    detailed_comments: List[CommentSection] = Field(default_factory=list)
    questions: List[QuestionGroup] = Field(default_factory=list)
    overall_assessment: str = ""
    overall_score: Optional[float] = None
