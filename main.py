import json
import os
import sys
import uuid
from dotenv import load_dotenv
from langgraph.types import Command
from graph import build_graph
from report import to_markdown

def main():
    load_dotenv()
    args, folder = sys.argv[1:], "outputs"
    if args[:1] == ["--out"]:
        folder, args = args[1], args[2:]
    missing = [k for k in ("GOOGLE_API_KEY", "ADZUNA_APP_ID", "ADZUNA_APP_KEY")
               if not os.getenv(k)]
    if missing:
        sys.exit(f"Missing in .env: {', '.join(missing)}")
    request = " ".join(args) or input("Hiring request: ")
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = graph.invoke({"request": request}, config)
    while "__interrupt__" in result:
        pause = result["__interrupt__"][0].value
        if "plan" in pause:
            print("Search plan:", pause["plan"])
            answer = input("Press Enter to approve, or type new titles: ") or "ok"
        else:
            for question in pause["questions"]:
                print("-", question)
            answer = input("Your answer: ")
        result = graph.invoke(Command(resume=answer), config)

    if "brief" not in result:
        sys.exit("Could not understand the role or country. Please try again.")
    markdown = to_markdown(result["brief"])
    os.makedirs(folder, exist_ok=True)
    with open(f"{folder}/brief.json", "w", encoding="utf-8") as file:
        json.dump(result["brief"], file, indent=2, ensure_ascii=False)
    with open(f"{folder}/brief.md", "w", encoding="utf-8") as file:
        file.write(markdown)
    with open(f"{folder}/questions.md", "w", encoding="utf-8") as file:
        asked = result.get("history", [])
        file.write(f"Request: {request}\n\n" + ("".join(
            f"Asked: {' / '.join(q['questions'])}\nAnswer: {q['answer']}\n\n"
            for q in asked) or "No clarifying questions were asked.\n"))
    print("\n" + markdown)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"The run failed ({type(exc).__name__}). Check keys and limits.")