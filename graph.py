import sqlite3
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.sqlite import SqliteStore
from langgraph.types import Send
from analysis import analyse_batch, write_brief
from nodes import (MAX_RETRIES, MIN_POSTINGS, approve_plan, ask_user, fetch, intake, plan)
from state import AgentState
from tools import COUNTRIES

def route_after_intake(state: AgentState) -> str:
    """Decision 1: is the request clear?"""
    if state["questions"]:
        return "ask_user"
    if not state["role"] or state["country"] not in COUNTRIES:
        return END
    return "plan"

BATCH_SIZE = 50

def route_after_fetch(state: AgentState):
    """Decision 2: enough postings?"""
    jobs = state["postings"]
    if len(jobs) < MIN_POSTINGS and state["attempts"] <= MAX_RETRIES:
        return "plan" 
    if not jobs:
        return "write_brief"
    return [Send("analyse_batch", {"role": state["role"],
                                   "batch": jobs[i:i + BATCH_SIZE]})
            for i in range(0, len(jobs), BATCH_SIZE)]

def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("intake", intake)
    graph.add_node("ask_user", ask_user)
    graph.add_node("plan", plan)
    graph.add_node("approve_plan", approve_plan)
    graph.add_node("fetch", fetch)
    graph.add_node("analyse_batch", analyse_batch)
    graph.add_node("write_brief", write_brief)

    graph.add_edge(START, "intake")
    graph.add_conditional_edges("intake", route_after_intake, ["ask_user", "plan", END])
    graph.add_edge("ask_user", "intake")  # re-read the request with the answers
    graph.add_edge("plan", "approve_plan")
    graph.add_edge("approve_plan", "fetch")
    graph.add_conditional_edges("fetch", route_after_fetch,
                                ["plan", "analyse_batch", "write_brief"])
    graph.add_edge("analyse_batch", "write_brief")
    graph.add_edge("write_brief", END)
    # The checkpointer saves the state so a paused run can resume
    # The store is saved to a file, so preferences survive restarts
    connection = sqlite3.connect("memory.db", check_same_thread=False,
                                 isolation_level=None)
    store = SqliteStore(connection)
    store.setup()
    return graph.compile(checkpointer=MemorySaver(), store=store)