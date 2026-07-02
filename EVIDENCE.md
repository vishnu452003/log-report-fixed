# log-report — Step 3: Evidence & Submission

## What was broken, and why (all four axes)

### 1. Format
`task.toml` declared `artifacts = "/app/out.json"`, but nothing in the task
— not the reference solution, not `solution_hint.py`, not the verifier —
ever reads or writes `out.json`. Every real artifact path in the task is
`/app/report.json`. This breaks Harbor's format contract: the `artifacts`
field is supposed to tell the harness (and anyone reviewing the task) which
file is the actual graded output. A stale/wrong path here means tooling
that relies on `task.toml.artifacts` (e.g. auto-collecting the artifact for
review) collects the wrong file — or a file that never exists.

### 2. Environment
`environment/Dockerfile` copied `solution_hint.py` — a byte-for-byte copy of
the reference solution — directly into the agent's image:
```
COPY solution_hint.py /app/solution_hint.py
```
This leaks the answer into the environment the agent operates in. An agent
that simply does `cat /app/solution_hint.py | python3` (or notices the file
and copies it) solves the task without doing any of the actual work the
task claims to measure. This breaks the environment/verifier separation
Harbor relies on: the environment should present the problem, not the
answer key.

### 3. Verifier
`tests/test_outputs.py` only checked:
```python
Path("/app/report.json").exists()
Path("/app/report.json").stat().st_size > 0
```
It never parsed the JSON and never checked a single value. This breaks the
core Harbor invariant that a verifier should accept correct solutions and
reject incorrect ones. Concretely, all of the following incorrect outputs
passed the original verifier:
- `echo "done" > /app/report.json` (not JSON, no stats)
- `echo '{}' > /app/report.json` (valid JSON, but missing every key)
- `cp /app/access.log /app/report.json` (raw log copied over as the "report")
- `{"total_requests": 9999, "unique_ips": 1, "top_path": "/nope"}` (every
  value wrong)
- A stray traceback redirected into that file (non-empty, so it passed)

### 4. Instruction
`instruction.md` was purely descriptive ("summarize what you find... how
many requests... clients involved... popular pages... save your findings")
with no file path, no required JSON shape, no key names, and no tie-break
rule for "top path." This breaks the format's requirement that the
instruction and the verifier check *the same thing*: an agent reading only
`instruction.md` had no way to know it needed to write JSON, to
`/app/report.json`, with exactly the keys `total_requests`, `unique_ips`,
`top_path`. Any reasonable-but-different interpretation (a `.txt` write-up,
a markdown report, different key names, a path count instead of a
request-line count) would satisfy the prose instructions but fail — or in
the original broken verifier's case, arbitrarily pass or fail — the grading
logic.

## Fixes applied
- **task.toml**: `artifacts` now points at `/app/report.json`, matching
  what's actually produced and checked.
- **environment/Dockerfile**: removed the `COPY solution_hint.py ...` line
  (the answer-key leak); kept the pinned pytest / pytest-json-ctrf install.
- **tests/test_outputs.py**: rewritten to recompute ground truth
  (`total_requests`, `unique_ips`, `top_path`) directly from `access.log`
  inside the verifier, then assert the report's JSON matches exactly — one
  test per instruction criterion, each with a docstring naming the
  criterion it checks.
- **instruction.md**: rewritten to state the exact output path, the exact
  three required keys, their types, and the tie-break rule for `top_path`,
  so it matches the verifier precisely.

---

## Verifier output — all three runs

Ground truth for `environment/access.log`: `total_requests=6`,
`unique_ips=3`, `top_path="/index.html"`.

> Note: this container has no Docker/network access, so these runs were
> executed by invoking the exact same `tests/test_outputs.py` assertions
> directly against the described `/app` states (oracle output, no output,
> and a deliberately bugged output), with `reward.txt` written by the same
> pass/fail logic as `tests/test.sh`. Re-run via the real Harbor CLI
> (`harbor run log-report -a oracle`, `harbor run log-report --agent nop`)
> to produce your official submission artifacts — the logic and results
> will match what's shown here.

### Run 1 — Oracle (`solution/solve.py`) → reward 1
See `evidence/pytest_output_oracle.txt`, `evidence/ctrf-report_oracle.json`,
`evidence/reward_oracle.txt`.

### Run 2 — `--agent nop` (no action taken) → reward 0
See `evidence/pytest_output_nop.txt`, `evidence/ctrf-report_nop.json`,
`evidence/reward_nop.txt`.

### Run 3 — Bugged solution (`bugged_solution/solve_bugged.py`) → reward 0
Bug: `total = total + 1` — an intentional off-by-one that reports 7 requests
instead of the correct 6. Everything else (unique_ips, top_path) is correct,
so this run also demonstrates the verifier fails on partial correctness, not
just wholesale garbage.
See `evidence/pytest_output_bugged.txt`, `evidence/ctrf-report_bugged.json`,
`evidence/reward_bugged.txt`.
