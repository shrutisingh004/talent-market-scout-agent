import operator
from typing import TypedDict, Annotated

class AgentState(TypedDict, total=False):
    request: str
    role: str             
    location: str   
    country: str       
    seniority: str     
    work_mode: str      
    currency: str         
    questions: list[str]  # clarifying questions waiting for an answer
    history: list[dict]   # questions asked and answers given
    assumptions: list[str]
    postings: list[dict]  # de-duplicated job postings
    errors: list[str]     # API problems, reported instead of crashing
    search_plan: dict     # titles, location, date range, target
    attempts: int         
    total_matches: int
    batch_results: Annotated[list, operator.add]
    brief: dict  