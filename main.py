import sys
import uuid
from dotenv import load_dotenv
from langgraph.types import Command
from graph import build_graph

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
    print(f"\nFound {len(result['postings'])} unique postings")
    for job in result["postings"][:5]:
        print(f"  {job['title']} | {job['company']} | {job['location']}")
    for error in result["errors"]:
        print("Warning:", error)


if __name__ == "__main__":
    main()