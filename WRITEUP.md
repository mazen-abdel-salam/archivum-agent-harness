# plan-verify-mcp — draft for the Kaggle Writeup (not final)

Commit: `<40-character SHA goes here>` — see `git rev-parse HEAD`.

Everything in this file is either a fact about the code in this repository or a slot marked
`[RUN]`. A `[RUN]` slot is filled from `runs/` only: the task id, the score, the tokens and the
trajectory line it came from. Nothing in the submitted Writeup may be an estimate.

## Headline finding

`[RUN]` One paragraph, written last, saying what actually separated passes from failures across
the tasks we ran. It must be something the runs show, not something we expected.

## 1. What the harness is (rubric 5, clarity; figure 1)

Three roles over the competition's WebSocket protocol, one model:

- **planner** (`bash`, `read_file`, no MCP): reads the task's project files and writes a plan —
  each deliverable with its path and format, the method, and the numbers a reviewer should
  recompute. Budgeted at 10% of the task clock.
- **worker** (every tool, including the task's MCP servers): does the work with the plan in
  front of it, computes with code, writes the deliverables. Stops with 22% of the clock left.
- **verifier** (fresh conversation, `bash` and `read_file` only): opens every deliverable
  against the task, recomputes the key numbers, replies `PASS` or a numbered list of gaps. Gaps
  go back to the worker for up to two fix rounds.

Every model call reports its tokens through the protocol's `usage` message, so each task's cost
is measured, not modelled. Figure 1 is the architecture diagram: `[RUN]` draw from this section.

## 2. Setup (what was actually run)

`[RUN]` A table: task id, discipline, grader type (`checks` / `rubric` / `checks-judge`), model,
wall time, input and output tokens, score. Only tasks that ran appear. Tasks we did not run are
named as not run, not averaged in.

- Judge: `[RUN]` name the judge model used for local `rubric` and `checks-judge` scoring.
- Models: `[RUN]` at least two, from different families, on the same task subset.

## 3. Failure analysis (rubric 1, 25 points)

`[RUN]` Figure 3: dev-set failure breakdown. Then, for each failure class, one concrete task:
what the agent did, what the deliverable showed, and what a licensed engineer would have done
differently. Candidate classes we expect to see, to be confirmed or dropped by the runs:

- a deliverable written at the wrong path or in the wrong format (nothing to grade);
- a unit or conversion error carried into the final number;
- a code clause or table looked up from memory instead of from the project files;
- stopping early: a required part of the answer missing;
- the verifier passing something a script then failed, or failing something correct.

Ablations `[RUN]`: the same tasks with the verifier disabled, and with the planner disabled, and
what each change did to the score.

## 4. One task, end to end (rubric 2, 25 points)

`[RUN]` Pick one task with a real trajectory and walk it: the engineer's workflow (read the
drawings, pull the governing clause, compute, check, issue), then the agent's trajectory against
it, quoting its actual tool calls. Where its reasoning held, where it took a shortcut, and which
skill separated the pass from the failure.

## 5. Cross-model generalizability (rubric 3, 15 points)

`[RUN]` Comparison table across models on the same task subset: score, tokens, wall time. Which
changes helped every model, which helped one, and where model choice moved accuracy more than
harness changes did.

## 6. Efficiency and scaling (rubric 4, 20 points)

`[RUN]` Figure 2: dev score against compute budget (calls, tokens, or verification attempts),
with the plateau marked and the remaining headroom estimated from what the failures were.

## 7. What did not work

`[RUN]` Ideas we tried and dropped, with the reason. If nothing was tried and dropped, say so.

## 8. Limits

- No internet inside the task container: no documentation lookups, so code clauses and material
  properties come from the project files or the model's own knowledge.
- The verifier only checks what a script can see; a rubric judge can still disagree with a
  deliverable that passes our checks.
- Context compaction replaces old turns with notes, which loses detail on long tasks.
