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
    request = " ".join(sys.argv[1:]) or input("Hiring request: ")
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = graph.invoke({"request": request}, config)
    while "__interrupt__" in result:
        for question in result["__interrupt__"][0].value["questions"]:
            print("-", question)
        answer = input("Your answer: ")
        result = graph.invoke(Command(resume=answer), config)

    if "postings" not in result:
        print("Could not understand the role or country. Please try again.")
        return
    markdown = to_markdown(result["brief"])
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/brief.json", "w", encoding="utf-8") as file:
        json.dump(result["brief"], file, indent=2, ensure_ascii=False)
    with open("outputs/brief.md", "w", encoding="utf-8") as file:
        file.write(markdown)
    print("\n" + markdown)

if __name__ == "__main__":
    main()