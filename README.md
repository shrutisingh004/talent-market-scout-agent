# Talent Market Scout Agent

A human-in-the-loop agent (LangGraph + LangChain) that turns a hiring request into an evidence-backed talent market brief.

It asks clarifying questions, lets you approve the search plan, fetches real postings from Adzuna, and writes a brief with confidence tags.

**Live demo:** https://joveo-talent-market-scout-agent.streamlit.app/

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
    python main.py "Data Analyst, Bangalore"   # terminal, saves to outputs/
    python main.py --out samples/ambiguous "Engineer, Texas"
    streamlit run app.py                       # web UI

## Graph
```mermaid
graph TD
  intake -->|unclear| ask_user --> intake
  intake -->|clear| plan --> approve_plan --> fetch
  fetch -->|too few, max 2 retries| plan
  fetch -->|Send, batches of 50| analyse_batch --> write_brief
  fetch -->|none found| write_brief
```

## Known limitations
- Adzuna covers a limited set of countries and returns shortened descriptions.
- The title filter is strict and can drop relevant jobs.
- Currencies are not converted.
- Demand is based on one job source, with no data on candidate supply.
- Remembered preferences are shared by everyone using one deployment.
- A paused run is lost if the program restarts.

## Confidence thresholds
| Insight | High | Medium | Low |
|---|---|---|---|
| Demand | 50+ relevant postings | 20-49 | under 20 |
| Salary | 30+ with pay and 30%+ disclose | 10+ with pay | fewer |
| Skills | never (descriptions are cut short) | 30+ postings | fewer |

A median needs a reasonable sample, and pay seen in only a few adverts may
not represent the market.
