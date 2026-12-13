from typing import Literal
from pydantic import BaseModel

class Insight(BaseModel):
    finding: str
    confidence: Literal["High", "Medium", "Low"]
    postings: int

class Brief(BaseModel):
    summary: str
    insights: list[Insight]
    suggested_title: str
    salary_band: str
    top_skills: list[str]
    hiring_outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str
    questions_and_answers: list[dict]
    postings_analysed: int
    assumptions: list[str]
    errors: list[str]

def to_markdown(b: dict) -> str:
    lines = ["# Talent market brief", "", "## Summary", b["summary"], "", "## Insights"]
    lines += [f"- **{i['confidence']}** ({i['postings']} postings): {i['finding']}"
              for i in b["insights"]]
    lines += ["", "## Recommendations",
              f"- Job title: {b['suggested_title']}",
              f"- Salary band: {b['salary_band']}",
              f"- Lead with: {', '.join(b['top_skills']) or 'not enough data'}",
              "", "## Hiring outlook",
              f"**{b['hiring_outlook']}**: {b['outlook_reason']}",
              "", "## Run notes", f"- Postings analysed: {b['postings_analysed']}"]
    lines += [f"- Asked: {' / '.join(qa['questions'])} Answer: {qa['answer']}"
              for qa in b["questions_and_answers"]]
    lines += [f"- Assumption: {a}" for a in b["assumptions"]]
    lines += [f"- Problem: {e}" for e in b["errors"]]
    return "\n".join(lines) + "\n"