# Talent Market Scout Agent: Write-up

## Architecture

The agent is a LangGraph `StateGraph`:

`intake → (ask_user → intake) → plan → approve_plan → fetch → analyse_batch → write_brief`

Two conditional edges make the key decisions:

- **Is the request clear?** If not, go to `ask_user`; otherwise, plan the search.
- **Enough postings?** With fewer than 30, return to `plan` (at most two retries: 30, then 60, then 90 days, with the last one covering the whole country). Otherwise, send batches of 50 to `analyse_batch` in parallel using `Send`.

The typed state holds the parsed request, question history, search plan, postings, batch results and final brief. `batch_results` uses `operator.add`, so parallel branches can append without overwriting each other.

The main design choice is that **the model reads language and code does the arithmetic**. The model interprets the request, suggests job titles, calls the search tool, extracts skills and writes the summary and outlook. Python removes duplicates, calculates pay ranges, counts skills and sets confidence tags, so these numbers can be traced to postings.

## Human-in-the-loop

The graph pauses in two places:

1. `ask_user`, when the request is ambiguous (at most two rounds, then it states its assumption).
2. `approve_plan`, before the first fetch, so the user can approve or edit the job titles.

Both use `interrupt()` and resume with `Command(resume=...)` on the same thread, with `MemorySaver` as the checkpointer. A resumed node runs again from the start, so neither node calls the model before pausing. A `SqliteStore` separately remembers the preferred currency across runs.

## Confidence thresholds

| Insight | High | Medium | Low |
|---|---|---|---|
| Demand | 50+ postings | 20–49 | under 20 |
| Salary | 30+ salaries and 30%+ disclosure | 10+ salaries otherwise | under 10 |
| Skills | never | 30+ postings | under 30 |

These are practical judgements, not statistically tested limits. Skills never reach High because the source text is incomplete.

## Failure modes

- **Skills are undercounted:** Adzuna returns shortened descriptions.
- **Relevant jobs can be missed:** a title must contain every word of a searched title.
- **Some duplicates remain:** reposts with slightly different titles are counted twice.
- **The hiring outlook is weak evidence:** it is the model's judgement, with no data on candidate supply.
- **Pay can be distorted:** hourly detection is a rough rule, and currencies are not converted.
- **Broadening changes the question:** the final retry may include jobs far from the requested location. The run notes record this.
- **Failures can end a run:** if both the main and fallback models fail while planning or writing, no brief is produced.

## What's next

- Add a second job source or fuller descriptions.
- Match near-duplicate postings more accurately.
- Convert currencies using a dated exchange rate.
- Store preferences per user and keep paused runs across restarts.
- Test skill extraction and relevance against hand-labelled postings, then adjust the thresholds.
