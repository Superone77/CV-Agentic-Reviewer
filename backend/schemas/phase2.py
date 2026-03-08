from pydantic import BaseModel
from typing import Optional


class ChainOfInquiry(BaseModel):
    level_1_question: str = ""
    level_2_question: str = ""
    level_3_question: str = ""


class StarStory(BaseModel):
    situation: str = ""
    task: str = ""
    action: str = ""
    result: str = ""
    full_script: str = ""


class Phase2Response(BaseModel):
    chain_of_inquiry: ChainOfInquiry
    star_story: StarStory
