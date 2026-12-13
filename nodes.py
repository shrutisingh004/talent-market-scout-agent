import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.store.base import BaseStore
from langgraph.types import interrupt
from pydantic import BaseModel, Field
from state import AgentState
from tools import COUNTRIES, search_jobs

MAX_CLARIFY_ROUNDS = 2

def get_llm(schema=None, tools=None):
    """Main model, with a second model used if the first one fails."""
    models = []
    for name in (os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
                 os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")):
        model = ChatGoogleGenerativeAI(model=name, max_retries=3)
        if schema:
            model = model.with_structured_output(schema)
        if tools:
            model = model.bind_tools(tools, tool_choice="any")
        models.append(model)
    return models[0].with_fallbacks(models[1:])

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

def intake(state: AgentState, *, store: BaseStore) -> dict:
    history = state.get("history", [])
    prompt = INTAKE_PROMPT.format(
        countries=", ".join(COUNTRIES), request=state["request"], history=history)
    result = get_llm(Intake).invoke(prompt)
    update = result.model_dump()
    update["country"] = update["country"].lower()

    # Never keep asking forever
    if len(history) >= MAX_CLARIFY_ROUNDS and update["questions"]:
        update["questions"] = []
        update["assumptions"].append(
            "Request still unclear after two rounds; used the best guess.")

    # Long-term memory: remembers the preferred currency across runs
    saved = store.get(("preferences",), "user")
    if update["currency"]:
        store.put(("preferences",), "user", {"currency": update["currency"]})
    elif saved:
        update["currency"] = saved.value["currency"]
        update["assumptions"].append(
            f"Used your remembered currency: {update['currency']}.")
    return update

def ask_user(state: AgentState) -> dict:
    answer = interrupt({"questions": state["questions"]})
    record = {"questions": state["questions"], "answer": answer}
    return {"history": state.get("history", []) + [record], "questions": []}

MIN_POSTINGS = 30
MAX_RETRIES = 2
DAYS = [30, 60, 90]

class Titles(BaseModel):
    titles: list[str] = Field(min_length=1, max_length=4)

def plan(state: AgentState) -> dict:
    attempt = state.get("attempts", 0)
    hint = "close variants" if attempt == 0 else "broader and related titles"
    result = get_llm(Titles).invoke(
        f"List up to 4 job title {hint} for: {state.get('seniority', '')} "
        f"{state['role']}. Plain job titles only.")
    return {"search_plan": {
        "titles": result.titles,
        "where": state["location"] if attempt < MAX_RETRIES else "",
        "max_days_old": DAYS[attempt],
        "target": MIN_POSTINGS,
    }}

def approve_plan(state: AgentState) -> dict:
    """Second pause: the user approves or edits the titles before fetching."""
    if state.get("attempts", 0) > 0:
        return {} 
    search = state["search_plan"]
    answer = interrupt({"plan": search})
    titles = [t.strip() for t in str(answer).split(",") if t.strip()]
    if not titles or str(answer).strip().lower() in ("ok", "yes", "y"):
        return {}
    return {"search_plan": {**search, "titles": titles[:4]}}

def title_matches(title: str, searched: list[str]) -> bool:
    """True if every word of at least one searched title is in the job title."""
    title = title.lower()
    return any(all(w in title for w in t.lower().split()) for t in searched)

FETCH_PROMPT = """Call search_jobs to collect postings for this plan.
Make one call per title. You may also request page 2 for the main title.
Titles: {titles}
Work mode: {work_mode}
Country code: {country}"""

def fetch(state: AgentState) -> dict:
    # The model decides how to call the tool and the code runs it.
    search = state["search_plan"]
    llm = get_llm(tools=[search_jobs])
    reply = llm.invoke(FETCH_PROMPT.format(
        titles=search["titles"], work_mode=state.get("work_mode", ""),
        country=state["country"]))

    postings = list(state.get("postings", []))
    errors = list(state.get("errors", []))
    total = state.get("total_matches", 0)
    seen = {dedupe_key(job) for job in postings}
    for call in reply.tool_calls[:6]:
        # Country, place and dates come from the plan, not from the model
        args = {**call["args"], "country": state["country"],
                "where": search["where"], "max_days_old": search["max_days_old"]}
        result = search_jobs.invoke(args)
        if result["error"]:
            errors.append(result["error"])
        total = max(total, result.get("total", 0))
        for job in result["postings"]:
            key = dedupe_key(job)
            if key not in seen and title_matches(job["title"], search["titles"]):
                seen.add(key)
                postings.append(job)
    return {"postings": postings, "errors": errors, "total_matches": total,
            "attempts": state.get("attempts", 0) + 1}

def dedupe_key(job: dict) -> tuple:
    """The same advert is often listed twice under different ids."""
    return tuple(job[k].strip().lower() for k in ("title", "company", "location"))