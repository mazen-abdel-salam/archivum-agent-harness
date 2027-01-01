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
