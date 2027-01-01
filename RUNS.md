# Run ledger

One row per real run, from the run's own `results.json` and `serve.log`. No estimates.

| run id | date (UTC) | task | grader | model | score | wall | failure class (from the log) |
|---|---|---|---|---|---|---|---|
| 53131817483 | 2027-01-01 11:26 | wind-diaphragm-shear | checks | gemini/gemini-3.8-flash | 0.000 | 21m | free-tier quota: 20 requests/day per model (429) |
| 53135163050 | 2027-01-01 11:58 | seismic-diaphragm-shear | checks | gemini/gemini-3.8-flash | 0.000 | 18m | free-tier quota: 20 requests/day per model (429) |
| 53138452699 | 2027-01-01 12:28 | wind-diaphragm-shear | checks | gemini/gemma-4-26b-a4b-it | 0.000 | 50m | harness finished ok; the model looped on the same reasoning block and never called a tool, so nothing was delivered |
| 53139464537 | 2027-01-01 12:37 | wind-diaphragm-shear | checks | openai-compatible/openai/gpt-oss-120b | 0.000 | 10s | endpoint rejected a streamed `channel` field echoed back (400) |
| 53141198468 | 2027-01-01 12:53 | wind-diaphragm-shear | checks | openai-compatible/openai/gpt-oss-120b | 0.000 | 6s | endpoint rejected `reasoning_content` echoed back (400) |
| 53142942799 | 2027-01-01 13:09 | wind-diaphragm-shear | checks | openai-compatible/openai/gpt-oss-120b | 0.000 | 114s | model called a tool that was not offered (`ls`), and the endpoint refused the turn (400) |
| 53144639614 | 2027-01-01 13:24 | wind-diaphragm-shear | checks | openai-compatible/openai/gpt-oss-120b | 0.000 | 310s | model streamed tool-call arguments that were not valid JSON (400) |
| 53146462587 | 2027-01-01 13:40 | wind-diaphragm-shear | checks | openai-compatible/openai/gpt-oss-120b | 0.000 | 278s | free tier limits a request to 8,000 tokens/minute; this task's context is 25,542 (413) |
| 53146472773 | 2027-01-01 13:40 | roof-deck-design | checks | openai-compatible/qwen/qwen3.8-27b | 0.000 | 3s | endpoint caps `max_completion_tokens` at 16,384 (400) |

## What each failure changed in the harness

- `channel`, `reasoning_content`, and any field a 400 names as unsupported: never echoed back, and a named field is dropped from the conversation and the call retried.
- A tool call naming a tool that was not offered: removed from the assistant turn, and the model is told which tools exist.
- Tool-call arguments that are not valid JSON: echoed back as `{}` so the turn is valid; the model gets the parse error as the tool result.
- A final message made of repeated `<thought>` blocks: thought blocks are stripped, and a reply that repeats the same passage six times gets one instruction to stop repeating and act.
- `MAX_OUTPUT_TOKENS` 32k to 16k, because a small-window model rejects the request outright above its cap.

## Run 10 — `wind-diaphragm-shear` on `gemma-4-26b-a4b-it` (run 53148082198)

Score **0**, status `harness: NonZeroAgentExitCodeError`, 1506 s, 132,086 input / 34,641 cached / 1,453 output.
Nothing was delivered: `empty wind-diaphragm-shear (0 file(s))` — "nothing to grade".

Cause, from `serve.log` and `plan-verify-mcp.txt`: Google returned **429 (daily quota exceeded)** and **503
(model overloaded)** repeatedly. The harness backed off correctly (5s, 15s, 30s, 60s, 120s) and then gave up:
`the harness gave up: InternalServerError: 503`. The harness behaved; the free tier did not.

Also noted: `submittal_spec.txt` in that container was **0 bytes** (written at run start). Unresolved — it may
be a second, independent cause for this task, or a fixture artefact of the failed container.

## Run 11 — the prose constraint gate, measured (`roof-deck-design`, run 53149859686)

Same task, same model (`gemini-3.1-flash-lite`), harness `a308302`: planner lists the hard constraints first,
verifier checks them one by one before any other gap.

| | baseline (run 53148089898) | prose gate (run 53149859686) |
|---|---|---|
| score | **0.081** | **0.0667** |
| input tokens | 2,370,728 | 3,607,751 (+52%) |
| output tokens | 20,445 | 20,126 |
| wall time | 588 s | 924 s (+57%) |

The gate did not just fail to help; it made the score worse, and the grader says why:
`O_raw` 0.7931 → **1.0000** (the design optimised better), `mean_h` 0.127 → **0.079** (more hard constraints
broken), `prec` 1.0 → **0.875** (one extra item that was not asked for).

Reading: told to check constraints, the model chased the objective harder and violated more constraints. Prose
is not a gate. The grader for this task defines **21 hard constraint families (H01–H21) and 7 soft (S01–S07)**,
nine of them evaluated per scenario across ten scenarios; that is not something a prompt sentence can hold.

Next change, from that evidence: an **executable** gate — the worker must write `constraints.py` with one
assertion per hard limit, the harness runs it, and a failing assertion blocks the submission and goes back as
the next instruction. Its cost is a tool call, not +52% of the tokens.
