import json
import os
import uuid
import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command
from graph import build_graph
from report import to_markdown

load_dotenv()
try:
    os.environ.update({k: str(v) for k, v in st.secrets.items()})
except Exception:
    pass

def run(graph_input):
    try:
        with st.spinner("Working..."):
            st.session_state.result = st.session_state.graph.invoke(
                graph_input, st.session_state.config)
    except Exception as exc:
        st.error(f"The run failed ({type(exc).__name__}). Please try again.")
        st.stop()
    st.rerun()

st.title("Talent Market Scout")
if "graph" not in st.session_state:
    st.session_state.graph = build_graph()

request = st.text_input("Hiring request", placeholder="Data Analyst, Bangalore")
if st.button("Start") and request:
    st.session_state.config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    run({"request": request})

result = st.session_state.get("result")
if result and "__interrupt__" in result:
    pause = result["__interrupt__"][0].value
    key = result["__interrupt__"][0].id  # a fresh text box for every pause
    if "plan" in pause:
        st.json(pause["plan"])
        titles = ", ".join(pause["plan"]["titles"])
        answer = st.text_input("Edit the job titles or keep them", titles, key=key)
    else:
        for question in pause["questions"]:
            st.write("•", question)
        answer = st.text_input("Your answer", key=key)
    if st.button("Continue") and answer:
        run(Command(resume=answer))
elif result and "brief" in result:
    markdown = to_markdown(result["brief"])
    st.markdown(markdown)
    st.download_button("Download Markdown", markdown, "brief.md")
    st.download_button("Download JSON", json.dumps(result["brief"], indent=2),
                       "brief.json")
elif result:
    st.warning("Could not understand the role or country. Please try again.")