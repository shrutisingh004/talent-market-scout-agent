import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.types import interrupt
from pydantic import BaseModel, Field
from state import AgentState
from tools import COUNTRIES, search_jobs

MAX_CLARIFY_ROUNDS = 2

def get_llm():
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), max_retries=3)

class Intake(BaseModel):
    """What we understood from the hiring request."""
    role: str = Field(description="Job title; empty if unknown")
    location: str = Field(description="City or state; empty for whole country")
    country: str = Field(description="Two-letter lowercase country code")
    seniority: str = ""
    work_mode: str = ""
    currency: str = ""
    questions: list[str] = Field(
        default_factory=list, max_length=3,
        description="Questions for the user; empty if the request is clear")
    assumptions: list[str] = Field(default_factory=list)

INTAKE_PROMPT = """You read hiring requests for a job market research tool.
Extract the fields. Ask 1-3 short questions ONLY if the answer would change
the search, for example:
- the role is broad ("Engineer" could be software, civil or mechanical)
- the location is missing or ambiguous ("Texas": whole state or one city?)
- the country is not one of: {countries}
Do not ask about optional details such as seniority or work mode.
If earlier answers are vague, pick the most sensible meaning and list it in
assumptions.

Request: {request}
Earlier questions and answers: {history}"""

def intake(state: AgentState) -> dict:
    history = state.get("history", [])
    prompt = INTAKE_PROMPT.format(
        countries=", ".join(COUNTRIES), request=state["request"], history=history)
    result = get_llm().with_structured_output(Intake).invoke(prompt)
    update = result.model_dump()
    update["country"] = update["country"].lower()

    # Never keep asking forever
    if len(history) >= MAX_CLARIFY_ROUNDS and update["questions"]:
        update["questions"] = []
        update["assumptions"].append(
            "Request still unclear after two rounds; used the best guess.")
    return update

def ask_user(state: AgentState) -> dict:
    # interrupt() pauses the graph. On resume this node runs again from the top, so there is deliberately no LLM call in here.
    answer = interrupt({"questions": state["questions"]})
    record = {"questions": state["questions"], "answer": answer}
    return {"history": state.get("history", []) + [record], "questions": []}

FETCH_PROMPT = """Find job postings for this hiring request by calling
search_jobs 2 or 3 times with different title variants.
Role: {role}
Seniority: {seniority}
Work mode: {work_mode}
Location: {location}
Country code: {country}
Look at postings from the last 30 days."""

def fetch(state: AgentState) -> dict:
    # The model decides what to search for; the code runs the tool.
    llm = get_llm().bind_tools([search_jobs], tool_choice="any")
    fields = ["role", "seniority", "work_mode", "location", "country"]
    reply = llm.invoke(FETCH_PROMPT.format(**{f: state.get(f, "") for f in fields}))

    postings, errors, seen = [], [], set()
    for call in reply.tool_calls[:4]:
        args = {**call["args"], "country": state["country"]}
        result = search_jobs.invoke(args)
        if result["error"]:
            errors.append(result["error"])
        for job in result["postings"]:
            # The same advert is often listed twice under different ids
            key = tuple(job[k].strip().lower() for k in ("title", "company", "location"))
            if key not in seen:
                seen.add(key)
                postings.append(job)
    return {"postings": postings, "errors": errors}