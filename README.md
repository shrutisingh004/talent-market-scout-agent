# Talent Market Scout Agent

A human-in-the-loop agent (LangGraph + LangChain) that turns a hiring request
into an evidence-backed talent market brief.

**Status:** work in progress. Intake, clarifying pause and job fetching work.

## Setup
Needs Python 3.10 or newer.

    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env           # Windows: copy .env.example .env

Add your keys to `.env`:
- Gemini: https://aistudio.google.com/apikey
- Adzuna: https://developer.adzuna.com

## Run
    python main.py "Data Analyst, Bangalore"
    python main.py "Engineer, Texas"