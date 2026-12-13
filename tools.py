import os
import time
import requests
from langchain_core.tools import tool

COUNTRIES = ["at", "au", "be", "br", "ca", "ch", "de", "es", "fr", "gb",
             "in", "it", "mx", "nl", "nz", "pl", "sg", "us", "za"]

def clean_posting(job: dict) -> dict:
    """Keep only the fields we need."""
    real_salary = str(job.get("salary_is_predicted", "0")) != "1"
    return {
        "id": str(job.get("id", "")),
        "title": job.get("title", ""),
        "company": (job.get("company") or {}).get("display_name", "Unknown"),
        "location": (job.get("location") or {}).get("display_name", ""),
        "created": job.get("created", ""),
        "description": job.get("description", ""),
        "salary_min": job.get("salary_min") if real_salary else None,
        "salary_max": job.get("salary_max") if real_salary else None,
        "url": job.get("redirect_url", ""),
    }

@tool
def search_jobs(what: str, country: str, where: str = "", max_days_old: int = 30,
                page: int = 1) -> dict:
    """Search live job postings."""
    if country not in COUNTRIES:
        return {"postings": [], "error": f"Unsupported country: {country}"}

    params = {
        "app_id": os.getenv("ADZUNA_APP_ID"),
        "app_key": os.getenv("ADZUNA_APP_KEY"),
        "what": what,
        "max_days_old": max_days_old,
        "results_per_page": 50,
    }
    if where:
        params["where"] = where

    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
    error = ""
    for attempt in range(3):
        try:
            response = requests.get(url, params=params, timeout=20)
            if response.status_code == 200:
                data = response.json()
                jobs = data.get("results", [])
                return {"postings": [clean_posting(j) for j in jobs], "error": "",
                        "total": data.get("count", 0)}
            error = f"Adzuna returned HTTP {response.status_code}"
            # Only rate limits (429) and server errors are worth retrying
            if response.status_code != 429 and response.status_code < 500:
                break
        except (requests.RequestException, ValueError) as exc:
            # Only the error type: the full message contains our API key
            error = f"Adzuna request failed: {type(exc).__name__}"
        if attempt < 2:
            time.sleep(2 ** attempt * 2)
    return {"postings": [], "error": error}