from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from nodes import ask_user, fetch, intake
from state import AgentState
from tools import COUNTRIES

def route_after_intake(state: AgentState) -> str:
    """Decision 1: is the request clear?"""
    if state["questions"]:
        return "ask_user"
    if not state["role"] or state["country"] not in COUNTRIES:
        return END  # nothing we can search for
    return "fetch"

def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("intake", intake)
    graph.add_node("ask_user", ask_user)
    graph.add_node("fetch", fetch)

    graph.add_edge(START, "intake")
    graph.add_conditional_edges("intake", route_after_intake, ["ask_user", "fetch", END])
    graph.add_edge("ask_user", "intake")  # re-read the request with the answers
    graph.add_edge("fetch", END)
    # The checkpointer saves the state so a paused run can resume
    return graph.compile(checkpointer=MemorySaver())