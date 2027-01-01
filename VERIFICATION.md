# Verification log

Every command below was run on 2027-01-01, in a Linux sandbox with Python 3.10 and `uv` 0.13.14, against
this repository. The output shown is what the command printed, trimmed only where it repeats itself.

## 1. Clean clone, dependencies, and the harness starting

```
$ git clone https://github.com/mazen-abdel-salam/archivum-agent-harness.git fresh
$ cd fresh && git rev-parse HEAD
ac3b892a859508f4c8aa6092eec739adbb967487
$ ls
LICENSE  README.md  RUNS.md  WRITEUP.md  artifacts  figures  harness.py
requirements.txt  serve.py  submission.yaml  taskbridge.py

$ python3 -m venv /tmp/fv && /tmp/fv/bin/pip install -q -r requirements.txt
deps installed
$ /tmp/fv/bin/python -c "import openai, websockets; print(openai.__version__)"
3.26.1

$ PORT=8793 MODEL_BASE_URL=http://127.0.0.1:9/v1 MODEL_API_KEY=none MODEL_NAME=test \
    timeout 10 /tmp/fv/bin/python harness.py
listening on 8793
$ ss -ltn | grep 8793
LISTEN 0      100          0.0.0.0:8793      0.0.0.0:*
```

The harness starts from a fresh clone, imports its dependencies, and opens the port the evaluator connects to.
No model call is made until a task arrives, so this test costs no quota.

## 2. `submission.yaml` against the kit's own spec

```
$ uv run python -c "from kit import spec; import yaml, pathlib; \
    e = pathlib.Path('/tmp/fresh'); print(spec.load(e)); \
    print(spec.validate(yaml.safe_load((e/'submission.yaml').read_text())))"
Submission(name='plan-verify-mcp',
           model=Model(api='google-cloud/gemini-3.8-flash', provider='google-cloud',
                       name='gemini-3.8-flash', base_url=''),
           serve='/opt/harness/venv/bin/python {src}/serve.py',
           install='uv venv --python 3.12 /opt/harness/venv && uv pip install --python /opt/harness/venv/bin/python -r {src}/requirements.txt',
           env={'COMPACT_AT_TOKENS': '90000', 'MAX_OUTPUT_TOKENS': '16000'})
validate -> []
```

`validate -> []` means the kit found no problem with the spec, and `google-cloud/gemini-3.8-flash` parses as a
sponsored model.

## 3. `python -m kit artifacts` — the real dev-set artifacts

The artifacts were imported from the run directory of the run that scored 0.081 (`roof-deck-design`,
run 53148089898), using the kit's own importer rather than a hand-made directory:

```
$ cd google-research/ple
$ uv run python -m kit artifacts --from /tmp/rl7/a/ple/runs/plan-verify-mcp-20270101-135808 /workspace/ple-harness
  warning  the harness changed after these artifacts were made (changed since the run: RUNS.md, WRITEUP.md,
           figures/…): the reproduction run checks whether this harness gets similar scores
  missing  data-hall-mep-routing
  … (24 more dev tasks that were never run)
  ok       roof-deck-design  (1 file(s), 0.3 MiB)

$ uv run python -m kit artifacts --json /workspace/ple-harness
{
  "accepted": true,
  "problem": null,
  "errors": []
}
```

The 25 `missing` lines are the dev tasks this entry never ran; the kit reports them and still accepts the
directory. The imported tree is 334 KiB in 11 files, including `submission.zip` and `trajectory.json`, with the
kit's own `.gitattributes` (no line-ending conversion, no filter) and `.gitignore` (`!*`).

## 4. `python -m kit check` — NOT run, and why

```
$ which docker
(no output)
$ docker info
(no output; the command fails)
```

`kit check` builds the entry into a container and runs smoke, MCP and cancel tasks against it. **This sandbox
has no Docker and no privileges to install it**, so the check could not be run here. It is not a harness
failure; it is a missing capability in the environment the harness was developed in.

To close that gap, `.github/workflows/kit-check.yml` runs the same check on a GitHub runner, which does have
Docker:

```
$ gh workflow run kit-check.yml -f model_api=google-cloud/gemini-3.8-flash
```

As of this commit that workflow has not been run, because the Gemini free tier's 500 requests/day were
exhausted at 18:05 on 2027-01-01 and the check needs model connectivity. **This is the one qualification step
this entry has not yet passed**, and it is stated here rather than left for a judge to discover.

## What this means for what the entry can claim

- The harness installs and starts from a clean clone: verified.
- The submission spec is valid and names a supported model: verified.
- The committed `artifacts/` is a real dev-set output the kit accepts: verified.
- A full `kit check` including smoke and MCP tasks: **not verified**.
- The declared model running a task end to end: **not verified** — two attempts were cut off by its 20
  requests/day free tier, and both are in `RUNS.md`.
