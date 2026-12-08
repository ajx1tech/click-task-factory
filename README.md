# Click Task Factory (Innodata AI Hackathon, Track 1)

Team **delusional** · Leader: Ajit Sharma

A reusable pipeline that turns a pinned commit of `pallets/click` (tag `8.5.1`,
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) into **Harbor-format feature-development task
packages** (instruction, reference patch, fail-to-pass + pass-to-pass tests, Dockerfile, task.toml)
and **refuses to emit a task unless it is validated**.

## What the factory does

```
repo @ base_commit ─▶ analyze ─▶ propose (LLM or catalog) ─▶ gate ─▶ package ─▶ validate ─▶ evidence
                       API map     instruction+patch+tests     │        Harbor      nop=0.0     report +
                                                               │        folder      oracle=1.0  mutation
                  gate: patch applies · feature tests FAIL at base · pass with patch ·
                        0 of 2373 existing tests regress · (existing tests re-run twice: flake filter)
```

* `factory analyze`  – public API map of the repo (feeds the LLM proposer).
* `factory propose`  – LLM (Anthropic / Gemini) proposes N new features as {instruction, patch, tests};
  `--provider stub --replay file.json` replays a saved response offline. Output lands in `catalog/`.
* `factory generate` – gate + package. Computes `fail_to_pass.json` / `pass_to_pass.json` *by running* the tests
  at the base commit and with the patch (never hand-written), rejects invalid tasks.
* `factory validate` – runs each package's real `tests/test.sh` for **nop** and **oracle**, then **mutation testing**
  of the lines the reference patch adds.
* `factory all`      – generate + validate.

## Quick start

```bash
scripts/setup.sh          # clone click@8.5.1, venv, deps (+ harbor==0.25.*)
scripts/run_all.sh        # build 5 tasks, validate, mutation test  (~2 min)
scripts/harbor_validate.sh   # OFFICIAL nop/oracle runs in Docker (needs Docker + harbor 0.25.x)
```

## The 5 sample tasks (all start from the same commit, all differ in behaviour)

| task | area | what changes |
|---|---|---|
| `duration-type` | `types.py` | new `click.DURATION` param type ("1h30m" → `timedelta`), error rules |
| `option-conflicts-with` | `core.py` Option | mutually exclusive options, command-line-only semantics |
| `group-aliases` | `core.py` Group | command aliases: lookup precedence, help output, canonical `info_name` |
| `group-default-command` | `core.py` Group | default subcommand: parse/invoke flow, `chain` rejection |
| `echo-json` | `utils.py` | `click.echo_json` with type coercions, keyword-only API |

Each package: `instruction.md` (only file the solver sees), `solution/solve.sh` + `solution.patch`,
`tests/` (`test.sh`, feature tests, `fail_to_pass.json`, `pass_to_pass.json`, grader), `environment/Dockerfile`
(builds repo at the recorded commit), `task.toml` (repo, `base_commit`, license).

## Validation evidence (see `evidence/validation_report.md`)

Local run (Python 3.12, real `tests/test.sh` of each package):

| task | nop | oracle | feature tests | regression tests | mutants killed |
|---|---|---|---|---|---|
| duration-type | 0.0 | 1.0 | 28 | 2373 | 15/15 |
| echo-json | 0.0 | 1.0 | 12 | 2373 | 5/5 |
| group-aliases | 0.0 | 1.0 | 10 | 2374 | 5/5 |
| group-default-command | 0.0 | 1.0 | 10 | 2374 | 10/10 |
| option-conflicts-with | 0.0 | 1.0 | 13 | 2373 | 7/7 |

Reward rule implemented in `factory/grade.py`: any regression failure → 0.0; all feature tests pass → 1.0;
otherwise share of passing feature tests. `test.sh` also restores the repo's own `tests/` from the base commit
before grading (anti-tampering).

## Honest limitations

* The 5 shipped tasks were authored with AI assistance (allowed) and committed in `catalog/`; the pipeline itself
  validates them and the `propose` stage can generate new ones, but live LLM proposal is not part of the recorded evidence
  (only its ingestion path was exercised with the `stub` provider).
* Local validation ran **without Docker**, using the packages' own `test.sh` against checkouts of the base commit. Run
  `scripts/harbor_validate.sh` for the official Harbor/Docker numbers.
* `pass_to_pass` excludes `tests/test_utils/test_echo_via_pager.py` (needs the host `less` binary → environment-dependent).
* Mutation testing is token-level (operators, constants, `not`/`is`) on added lines only: a signal, not a proof.
* One repository (click) is supported by the shipped Dockerfile/runner templates; zod/jsoncpp need new runner templates.

## Tools and models declared

Python 3.12, pytest, git, Harbor 0.25.x, Docker; Antigravity IDE with Gemini (development assistance), Claude (task
authoring assistance). Optional pipeline LLM calls: Anthropic / Gemini REST APIs via env keys.

## Live Evaluation Workbench

`web/` is a FastAPI app that runs the real gate on demand (git worktree + pytest + `tests/grade.py`):
inspect any task, run nop / oracle / mutation attack, download the Harbor `.zip`, and grade any candidate patch.

```bash
pip install -r requirements-web.txt && git clone https://github.com/pallets/click click && git -C click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 && pip install -e ./click
uvicorn web.app:app --port 7860
```
Deployed with the root `Dockerfile` on Hugging Face Spaces (Docker SDK). API keys are removed from the process
environment at start-up so patches graded in the sandbox cannot read them.
