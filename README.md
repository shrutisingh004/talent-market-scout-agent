# Talent Market Scout Agent

A human-in-the-loop agent (LangGraph + LangChain) that turns a hiring request
into an evidence-backed talent market brief.

## Setup (Windows)

    python -m venv .venv
    .venv\Scripts\activate     
    pip install -r requirements.txt
    copy .env.example .env          

Add your keys to `.env`:
- Gemini: https://aistudio.google.com/apikey
- Adzuna: https://developer.adzuna.com

## Run
    python main.py "Data Analyst, Bangalore"
    python main.py "Engineer, Texas"
