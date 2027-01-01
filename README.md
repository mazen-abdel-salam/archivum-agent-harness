# plan-verify-mcp — a planner/worker/verifier harness for PLE

**What this entry can and cannot claim, in one paragraph.** Every score in this entry was produced on
`gemini/gemini-3.1-flash-lite` with a personal API key. That model is **not** on the competition's list of 14
supported `google-cloud/*` models, so `submission.yaml` declares `google-cloud/gemini-3.8-flash`, the supported
model from the same family. That declared model could not be run to a scored task: its free tier allows **20
requests per day**, and a single PLE task needs **77 to 300**. The three tasks with real scores (0.081, 0.0222,
0.0143) are all on the unsupported model, and `RUNS.md` records every run, including the ones that failed for
reasons that had nothing to do with engineering.

An entry for the Kaggle competition *Google – Agent Harness on Physical-Engineering's Last Exam*.
It drives one Google-sponsored model through a Physical-Engineering's Last Exam task in three
roles, and the last role exists because the failures we saw were not calculation failures: they
were deliverables that were never opened again.

## What runs

```
planner  (bash, read_file, no MCP)      reads the task's files, writes a plan:
                                        each deliverable, its path and format,
                                        the method, and the numbers to recompute
   |
worker   (bash, read_file, write_file,  does the work with the plan in front of it,
          edit_file, every MCP tool)    computes with code, writes the deliverables
   |
verifier (bash, read_file, fresh         opens each deliverable against the task,
          conversation, no MCP)         recomputes the key numbers; replies PASS
   |                                    or a numbered list of gaps
   +--> gaps go back to the worker for up to 2 fix rounds
```

The worker's summary is the task's `final_message`. Time is budgeted by role: the planner gets
10% of the task's clock, the worker stops with 22% left, and the verifier and the fix rounds
share what remains, so no role can eat the deadline. Every model call reports its tokens, so a
run's cost can be measured rather than estimated.

## Why three roles

- A single loop writes a file and moves on. Reading the same file back with fresh eyes catches
  the class of failure that costs the most in this benchmark: a deliverable at the wrong path,
  in the wrong format, or missing a part of the answer that was asked for.
- The verifier never shares the worker's conversation. It cannot inherit the worker's belief
  that something was done.
- The plan is cheap insurance for long-horizon tasks: the worker starts with the deliverable
  list instead of discovering it halfway through.

## Files

| File | What it is |
|---|---|
| `serve.py` | the harness: roles, tool dispatch, MCP client, context compaction, retries |
| `harness.py` | the entry point the rules name; it runs `serve.py`, so the two are the same program |
| `artifacts/` | the dev-set output of a real run (`roof-deck-design`, score 0.081), imported with `python -m kit artifacts --from` |
| `taskbridge.py` | the WebSocket serve protocol (vendored from the competition kit) |
| `submission.yaml` | how the evaluator installs and starts the harness, and which model it calls |
| `requirements.txt` | `openai`, `websockets` |
| `RUNS.md` | every run, with its score, cost and failure class — no estimates |
| `VERIFICATION.md` | the commands used to check this entry, and exactly what they printed |
| `WRITEUP.md` | the competition writeup |

## Local runs

Start it with `python harness.py` (or `python serve.py`) after installing `requirements.txt`; it listens on
`$PORT`.

The harness reads `MODEL_BASE_URL`, `MODEL_API_KEY` and `MODEL_NAME` from the environment, so it
runs against any OpenAI-compatible endpoint. The competition runs it with
`uv run python -m kit check .` and `uv run python eval/run.py .` from a clone of
[`google-research/ple`](https://github.com/google-research/ple); both need Docker.

## Limits we know about

- No internet inside the task container, so no documentation lookups: code clauses and material
  properties must come from the project files or the model's own knowledge.
- The verifier can only check what a script can see. A rubric judge may still disagree with a
  deliverable that passes our checks.
- Context compaction replaces old turns with notes. On tasks with hundreds of tool results that
  loses detail the worker may need again.
- The harness never got to run the declared `google-cloud/gemini-3.8-flash` to a scored task, so
  its behaviour on that endpoint is untested beyond two runs that the free tier cut off.
