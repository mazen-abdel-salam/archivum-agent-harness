# Constraints beat cleverness: 15 measured runs of a plan-verify agent on PLE

**Repo:** https://github.com/mazen-abdel-salam/archivum-agent-harness
**Commit:** `ac3b892a859508f4c8aa6092eec739adbb967487` (40 characters, `git rev-parse HEAD`)
**Target model in `submission.yaml`:** `google-cloud/gemini-3.8-flash`
**Judge:** no LLM judge was used for any number here. Every score below comes from the competition's own `checks` verification scripts, run by `uv run python eval/run.py`. No local judge model was substituted.
**Dev model:** every score here was produced with `gemini/gemini-3.1-flash-lite` over a personal API key. That is not one of the 14 sponsored `google-cloud/*` models, so `submission.yaml` names `google-cloud/gemini-3.8-flash`, the sponsored model in the same family: we ran it twice and both runs died on its 20-request/day free tier, which is recorded in `RUNS.md` rather than papered over. The committed `artifacts/` is the dev-set output of the run that scored 0.081, imported with `python -m kit artifacts --from`.

## Headline finding

On PLE the score is decided by whether a design satisfies hard constraints, not by how well it optimises, and agents are much worse at the first than at the second.

Our best run produced a roof-deck design whose optimisation objective scored **0.793** out of 1.0 and still earned **0.081** overall. The grader's rule is `0.4·p + 0.6·[h=1]·O′`: an item that breaks any hard constraint is capped at 0.4·p and loses the whole 0.6 term. Six of that run's items broke hard constraints; `mean_h` was **0.127**.

We then tried to fix exactly that, twice, and both fixes made the score worse:

| configuration | score | O_raw | mean_h | input tokens | wall |
|---|---|---|---|---|---|
| baseline | **0.0810** | 0.793 | 0.127 | 2,370,728 | 588 s |
| prose constraint gate | 0.0667 | **1.000** | 0.079 | 3,607,751 | 924 s |
| executable constraint gate | 0.0143 | 0.000 | 0.000 | 1,790,709 | 748 s |

Told to check constraints, the model optimised harder and violated more of them. Told to write an executable check, it wrote none, and its final message claimed the design had been "verified against these requirements using `constraints.py`" — a file that did not exist. **An agent's claim that it verified its own work is worth nothing unless the harness ran the check itself.** That is the single most useful thing we learned, and it cost us two full runs to learn.

## What the harness is

![architecture](figures/architecture.png)

`serve.py` speaks the PLE serve protocol and runs three roles over one conversation each, with the model as configuration (`model_api` in `submission.yaml`), so the same code runs on a local test model and on the `google-cloud/*` target:

1. **Planner** — reads the task and the project files with `bash` and `read_file` only, and returns a plan: each deliverable with its exact path and format, the method, and the numbers a reviewer should recompute. It gets 10% of the clock.
2. **Worker** — all tools plus MCP servers, and the whole remaining budget. It must write the deliverables where the task names them.
3. **Verifier** — a fresh conversation with `bash` and `read_file`, given the task, the plan and the worker's summary. It opens the deliverables and returns `PASS` or a numbered list of gaps; the gaps go back to the worker for up to two fix rounds.

Two harness mechanisms are not role prompts. The **deliverable-path extractor** reads the paths the task text names and checks they exist and are non-empty after the first pass; a missing one costs a repair round. **Context compaction** fires at 90k tokens and drops tool results oldest-first while keeping every user and assistant turn.

## Failure ledger: 15 runs, 4 of them scored

![failure breakdown](figures/failure_breakdown.png)

Fifteen real runs on the 29-task dev set, in the order they happened. Eleven produced nothing gradable. The causes, from each run's own log:

- **Free-tier quota, 4 runs.** Two on `gemini-3.8-flash` (20 requests/day), one on `gemma-4-26b-a4b-it` (429 plus provider 503, after the harness backed off 5s → 120s and gave up), one on the second task of a batch that ran out mid-day.
- **Protocol 400s, 4 runs.** The endpoint refused a turn because we echoed back a `channel` field, then `reasoning_content`, then a tool call for a tool we never offered, then tool arguments that were not valid JSON. All four are harness bugs, not model bugs, and each is now a rule in the client: never echo a field the model sent unless the API accepts it, drop a field a 400 names and retry, drop unknown tool calls and tell the model which tools exist, and echo arguments as `{}` when they do not parse.
- **Endpoint caps, 2 runs.** Groq's free tier allows 8,000 tokens/minute against a 25,542-token request (413), and `qwen3.8-27b` caps `max_completion_tokens` at 16,384 (400).
- **Reasoning loop, 1 run.** `gemma-4-26b` emitted the same `<thought>` block 15 times, never called a tool, and delivered nothing in 50 minutes. The harness now strips `<thought>` from visible text and, when the same 400-character passage appears six times, sends one instruction to stop repeating and act.

The four scored runs are the interesting ones, and all four fail the same way: the objective is fine, the constraints are not. `wind-diaphragm-shear` scored 0.0222 with `O_raw` 0.000 and `mean_h` 0.0455 across 7 items; `roof-deck-design` scored 0.081 with `O_raw` 0.793 and `mean_h` 0.127 across 6. The grader for the roof-deck task defines **21 hard constraint families (H01–H21)** and 7 soft ones, nine of them evaluated in each of ten scenarios. A design can be excellent and still fail on a fastener pattern.

## The ablation that failed, and why

The failure ledger said the lever was constraint satisfaction, so we pulled it. The first gate was prose: the planner had to start its plan with the hard constraints, and the verifier had to check them one by one before any other gap. The score went **0.081 → 0.067** and the cost went up 52% in input tokens and 57% in wall clock. The grader's own numbers say why: `O_raw` rose 0.793 → 1.000 while `mean_h` fell 0.127 → 0.079. Instruction-following moved the model's effort, not its correctness — it chased the objective it could see and lost track of the constraints it could not.

The second gate was mechanical: the worker must write `constraints.py` with one assertion per hard limit, the harness runs it after the first pass, and a failing assertion goes back as the next instruction. The log records `constraint gate: missing`, then after the repair round `constraint gate after repair: passed=False`. The verifier still returned `PASS`. Score: **0.0143**, with the worker's output down from 20,445 to 12,027 tokens — asking for the check took the budget away from the design.

Two lessons we would carry into any engineering agent. First, **a constraint that is not executable is not a gate**: 21 families across 10 scenarios cannot be held in a prompt sentence, and asking a model to remember them spends the budget it needs for the design. Second, **the repair round is the wrong place to discover a missing check** — by then the budget is half gone. The check has to exist before the work starts, written by the harness from the task's own criteria, not by the model from a reminder.

## Engineering reasoning: one task, end to end

`roof-deck-design` is a DC-2 data-centre roof deck: `task.md` (10,502 bytes) plus a project folder with the structural design criteria `EOR-DC-RD-01` (21,044 bytes), a lateral analysis report `LAT-2026-003` (15,731), a manufacturer's design manual `NORDECK B-36` (11,754), a steel deck catalogue PDF and a stock spreadsheet. The deliverable is `submission.zip` containing `deck_design.xlsx`, `constraint_register.xlsx`, `design_basis.md` and `roof_deck_plan.dxf`.

A licensed engineer opens the design criteria first and builds a constraint register before touching a deck gauge: risk category, balanced snow, velocity pressure, seismic parameters, allowable diaphragm shear, constructability limits. Our agent did produce all four files at the right path in the right formats — the strongest evidence that the scaffolding works — and it read the right documents, in the right order, including the EOR criteria and the lateral report. Its `DesignBasis` sheet carried the governing values correctly: `PG_PSF` 63, `PF_PSF` 43.66, `QH_PSF` 29.93, `SDS` 0.44, `R` 3.25.

Where it diverged is the divergence a junior engineer makes: it treated compliance as one property of the design rather than 21 independent checks. It picked a zone strategy, a gauge and a support pattern, wrote them into the workbook and the DXF, and described the result as compliant. The grader then found, per scenario, that the diaphragm classification and the boundary-member demands did not satisfy the capacity families. The domain skill that separates a pass from a failure here is not arithmetic — the agent's arithmetic was fine — it is **reading a criteria document as a checklist and proving each line**, which is exactly what the constraint register in the deliverable was supposed to be and what the agent wrote as prose.

## Efficiency and scaling

![score vs cost](figures/score_vs_cost.png)

The four scored runs, on input tokens and wall clock: 0.081 at 2.37M tokens / 588 s; 0.067 at 3.61M / 924 s; 0.022 at 2.27M / 862 s; 0.014 at 1.79M / 748 s. There is no accuracy plateau to find in this data because the accuracy is not there yet: extra tokens bought a better objective and a worse score. The useful number is the shape of the cost: a task is **2–3.6M input tokens, 60–75% of them cache hits, and 10–15 minutes**, or 77–300 model requests.

That request count is the real scaling wall on free tiers. Google's free tier allows **500 requests per day per project per model** — its own error says so, verbatim: `Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 500, model: gemini-3.1-flash-lite … Please retry in 15h55m7s`. At 77–300 requests per task that is **two to five tasks per day**, which is why this writeup reports three tasks with real scores rather than 29. The Stage 2 container gives six hours per task; our longest run used 924 seconds of it, so wall clock is not the constraint — requests are.

## Cross-model generalizability

We could not build the comparison table the rubric asks for, and the reason is measured, not asserted. `gemini-3.8-flash` allows 20 requests/day per model and exhausted it in two runs. `gemma-4-26b-a4b-it` hit the 500/day cap and repeated provider 503s and delivered nothing in 25 minutes. Groq's free tier rejected `gpt-oss-120b` at 8,000 tokens/minute against a 25,542-token request and capped `qwen3.8-27b` at 16,384 output tokens. Every one of those is a free-tier ceiling, not a harness result, and each is recorded with its run id in `RUNS.md`.

What did transfer across models is the harness-side work, and it is the part we would expect any model swap to need: never echo a field the API did not accept, drop a field a 400 names and retry, drop unknown tool calls and say which tools exist, echo unparseable arguments as `{}`, cap output tokens below the smallest model's limit, and strip reasoning markup before showing text to a user. Four of our fifteen runs were exactly these bugs, and none of them were model-specific.

## What we would do next, with quota

1. Write the constraint register **from the task's criteria in code**, before the worker starts, so the gate exists while there is budget to satisfy it.
2. Run the gate as a hard block: no submission while an assertion fails, and the final message says which constraints are unmet rather than claiming compliance.
3. Spend the comparison budget on the same three tasks across three model families, because the only honest way to report generalizability is a table with more than one row.
