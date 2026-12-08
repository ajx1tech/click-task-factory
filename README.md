# 🏭 Click Task Factory --- Automated Harbor v0.25.0 Benchmark Generator & Live Evaluation Workbench

[![Innodata AI Hackathon
2026](https://img.shields.io/badge/Innodata_AI_Hackathon_2026-Track_1_%7C_Coding_Task_Factory-1565C0?style=for-the-badge)](https://github.com/ajx1tech/click-task-factory)
[![Harbor Official Docker
CI](https://github.com/ajx1tech/click-task-factory/actions/workflows/harbor-validate.yml/badge.svg)](https://github.com/ajx1tech/click-task-factory/actions/workflows/harbor-validate.yml)
[![Live Workbench on
Render](https://img.shields.io/badge/Live_Demo-Render_Docker_Service-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://click-task-factory.onrender.com)
[![Harbor
Interface](https://img.shields.io/badge/Harbor_CLI-v0.25.0_%7C_Schema_1.4-22D3EE?style=for-the-badge)](https://www.harborframework.com/)
[![Target
Repository](https://img.shields.io/badge/Target_Repo-pallets%2Fclick_%40_8.5.1-FB923C?style=for-the-badge&logo=python&logoColor=white)](https://github.com/pallets/click/tree/cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)

**Team `delusional`** · **Team Leader:** Ajit Sharma\
**Live Deployed Workbench:** <https://click-task-factory.onrender.com>\
**GitHub Repository:** <https://github.com/ajx1tech/click-task-factory>\
**Walkthrough Video & Proof Archive:** [Google Drive Demo
Folder](https://drive.google.com/drive/folders/1MUPT4MX6vydNBQABaeDn56MWTITip6yS)

------------------------------------------------------------------------

## 1. Executive Summary & Relevance to Track 1 Problem Statement

Static coding benchmarks (such as historical issue-mining suites) suffer
from training-data contamination, manual curation bottlenecks, and
unverified test suites that either pass without a fix or allow broken
solutions through.

**Click Task Factory** solves **Track 1 (Coding Task Factory)** of the
**Innodata AI Hackathon 2026** by engineering a **repeatable,
proof-first task generation and verification factory** rather than a
collection of hand-written scripts. Starting from a verified, unmodified
baseline commit of **`pallets/click` v8.5.1**
(`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), the factory:

1.  **Discovers API Surfaces:** Statically analyzes the repository
    (`148` public symbols across `17` modules and `21` test files) to
    ground task proposals and prevent collisions with existing upstream
    functionality.
2.  **Synthesizes Substantively Distinct Feature Tasks:** Produces
    realistic new feature-development tasks (never bug fixes, never
    wording/cosmetic rewrites) across orthogonal behavioral domains.
3.  **Packages to Official Harbor v0.25.0 Standard:** Emits
    self-contained containerized task directories (`instruction.md`,
    `task.toml` schema `1.4`, `environment/Dockerfile`,
    `solution/solve.sh` + `solution.patch`, and SWE-bench-style
    `tests/fail_to_pass.json` + `tests/pass_to_pass.json`).
4.  **Enforces a Deterministic Validity Gate & Mutation Guard:** Refuses
    to emit any task unless `nop` scores `0.0` (baseline fails feature
    tests), `oracle` scores `1.0` (reference implementation passes all
    feature tests), **2,373--2,374** existing regression tests remain
    intact, and token-level mutation testing proves the feature tests
    kill broken patches (**42/42 mutants killed**).
5.  **Provides Closed-Loop Self-Repair & Live Cloud Evaluation:**
    Deployed as a containerized FastAPI workbench on **Render**
    ([`click-task-factory.onrender.com`](https://click-task-factory.onrender.com)),
    allowing evaluators to run real `git worktree` + `pytest` checks,
    grade candidate patches, inspect AST maps, and generate new
    self-repaired Harbor `.zip` packages live in the browser.

### Alignment with Track 1 Evaluation Rubric

  ------------------------------------------------------------------------------------------------
  Judging Criterion               Weight            How Click Task Factory Delivers
  --------------------- --------------------------- ----------------------------------------------
  **Working &                     **25%**           Single-command CLI (`python -m factory all`),
  Repeatable                                        automated GitHub Actions parallel Docker CI
  Implementation**                                  (`5/5 PASS`), and live closed-loop LLM
                                                    generator with bounded self-repair
                                                    (`factory/self_repair.py`).

  **Validation                    **25%**           Empirically measured `fail_to_pass.json` &
  Evidence**                                        `pass_to_pass.json`, `0.0` (`nop`) / `1.0`
                                                    (`oracle`) rewards across local + Linux Docker
                                                    runs, double-run flake filtering, and `42/42`
                                                    token-level mutation kills.

  **Meaningful Task               **20%**           5 distinct behavioral features spanning custom
  Variation**                                       parameter parsing (`types.py`), option
                                                    conflict constraints (`Option`), group alias
                                                    lookup/help routing (`Group`), group fallback
                                                    execution (`Group`), and structured JSON
                                                    output (`utils.py`).

  **Originality &                 **15%**           Source-grounded search-and-replace synthesis
  Engineering                                       (eliminating raw diff line-number
  Judgment**                                        hallucinations), traceback-driven repair
                                                    loops, anti-tamper test resets, and
                                                    environment key isolation in the live sandbox.

  **Practical Impact &            **15%**           Zero-setup live web console on Render
  Communication**                                   (`https://click-task-factory.onrender.com`),
                                                    one-click Harbor `.zip` exports, and
                                                    transparent documentation of scope and
                                                    limitations.
  ------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## 2. System Architecture & End-to-End Flow

\`\`\`mermaid flowchart LR subgraph Input\["1. Pinned Repository &
Inputs"\] A\["pallets/click @ 8.5.1`\nSHA`{=tex}: cf19179e..."\]
B\["Catalog Specs OR`\nLive `{=tex}LLM (Gemini / Groq)"\] end

    subgraph Core["2. Python Factory Core (factory/)"]
        C["analyze.py\nAST API Map (148 symbols)"]
        D["propose.py & self_repair.py\nSearch/Replace JSON + Repair Loop"]
        E["core.py Worktree Gate\napply -> nop fail -> oracle pass -> 0 regressions"]
        F["core.py Mutation Engine\nToken-level patch mutator"]
    end

    subgraph Outputs["3. Verified Harbor v0.25.0 Outputs"]
        G["tasks/<id>/ Packages\ninstruction.md, task.toml (v1.4),\nDockerfile, solution/, tests/"]
        H["GitHub Actions Docker CI\n5/5 Parallel Jobs PASS"]
        I["Render Live Workbench\nclick-task-factory.onrender.com"]
    end

    A --> C --> D --> E
    B --> D
    E -- "Fail: feed traceback\n(up to 3 repair rounds)" --> D
    E -- "Pass: flake-filtered\nf2p & p2p lists" --> G
    G --> F --> H
    G --> I

Pipeline Execution LifecyclePlaintextrepo @ cf19179e ─▶ analyze ─▶
propose / self-repair ─▶ deterministic gate ─▶ package ─▶ validate ─▶
evidence API map search/replace edits │ Harbor nop=0.0 42/42 mutants +
traceback repair │ v0.25.0 oracle=1.0 + Render UI gate: patch applies ·
feature tests FAIL at base · pass with patch · 0 of 2,373+ existing
tests regress · (existing tests run twice to drop flakes) 3. Key
Innovations & Differentiating EngineeringClosed-Loop Self-Repairing Task
Generator (factory/self_repair.py):Raw unified diffs emitted by LLMs
frequently fail git apply due to hallucinated line numbers (explicitly
captured in our Round-1 proof log evidence/live_llm_proposer_proof.md).
Our Round-2 architecture reads the real base file
(src/click/`<module>`{=html}.py and src/click/**init**.py), prompts the
model for verbatim search → replace blocks, synthesizes a
guaranteed-valid patch via git diff inside an isolated git worktree,
runs py_compile + nop + oracle + regression checks, and feeds exact
pytest tracebacks back into up to 3 automated repair rounds before
exporting a valid Harbor v0.25.0 .zip.Empirically Measured Test
Contracts (Zero Hand-Written Test Lists):fail_to_pass.json and
pass_to_pass.json are generated by executing pytest with a custom JSON
reporting plugin (factory/pytest_report.py) on the unmodified base
commit (runs=2 flake filter) and again with solution.patch
applied.Anti-Tamper Grading Harness (tests/test.sh &
factory/grade.py):Before running evaluation tests inside Docker, test.sh
resets tests/ back to base_commit (git checkout -q "\$BASE_COMMIT" --
tests && git clean -fdq -- tests) so an evaluated AI agent cannot modify
existing tests to game the score. Grading enforces the exact Harbor
reward contract: 0.0 if any regression fails, 1.0 if all feature and
regression tests pass, otherwise passed_feature /
total_feature.Token-Level Reference Patch Mutation Testing
(factory/core.py):Automatically mutates operators, constants, and
boolean logic (not/is) across lines added by solution.patch and runs the
test suite against every mutant. During development, mutation testing
exposed two weak assertions, which were strengthened until 42/42 mutants
(100%) were detected.Hardened Cloud Evaluation Sandbox (web/app.py):In
the deployed Render container, GEMINI_API_KEY and GROQ_API_KEY are
popped out of os.environ into in-memory storage at startup so untrusted
patches executed by pytest subprocesses can never read credentials.
Candidate patches are restricted strictly to src/ paths and executed
inside ephemeral git worktree checkouts.4. Technologies
UsedCategoryTechnologyRole in Click Task FactoryCore LanguageFactory
core (factory/), AST analyzer, worktree orchestrator, mutator, and
graderBenchmark InterfaceStandardized task packaging (schema_version =
"1.4"), harbor lint, and harbor runTarget CodebasePinned at commit
cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 (BSD-3-Clause)Test
FrameworkFeature and regression test execution with custom
pytest_report.py JSON hookVersion ControlIsolated throw-away checkouts,
git diff synthesis, and anti-tamper resetsContainers & CI Reproducible
Linux container execution and 5-job parallel Harbor nop/oracle
validationWeb Backend & UI Live Evaluation Workbench (web/app.py +
web/static/index.html)Cloud HostingProduction deployment at
https://click-task-factory.onrender.comLLM Providers Multi-provider REST
proposal & self-repair chain with live model discovery5. Validated Task
Packages & Empirical EvidenceAll five tasks start from the identical
clean commit (cf19179e8e2fd54c601378cec9e0d21bb12b6fb1), introduce
features verified absent upstream, and target distinct behavioral
mechanisms:Task IDTarget Module / ClassBehavioral Feature Addednop
Rewardoracle RewardFeature Tests (f2p)Regression Tests (p2p)Mutants
KilledOfficial Harbor Docker
CIduration-typesrc/click/types.pyclick.DURATION ParamType ("1h30m" →
timedelta, min/max bounds, error handling)0.01.0282,37315 /
15PASSoption-conflicts-withsrc/click/core.py (Option)Mutually exclusive
conflicts_with option rules & CLI-only conflict semantics0.01.0132,3737
/ 7PASSgroup-aliasessrc/click/core.py (Group)Multi-alias subcommand
routing, lookup precedence, help output, canonical
info_name0.01.0102,3745 / 5PASSgroup-default-commandsrc/click/core.py
(Group)Fallback default_command execution on Group with chain=True
rejection0.01.0102,37410 /
10PASSecho-jsonsrc/click/utils.pyclick.echo_json keyword-only structured
JSON output helper (indent, sort_keys, err)0.01.0122,3735 / 5PASSTotal /
Aggregate4 core modules5 orthogonal feature behaviorsAll 0.0All
1.0732,373--2,37442 / 42 (100%)5 / 5 PASSHarbor Task Package Anatomy
(tasks/`<task_id>`{=html}/)Plaintexttasks/duration-type/ ├──
instruction.md \# Complete problem specification (only file shown to
evaluated AI agent) ├── task.toml \# Harbor v0.25.0 metadata
(schema_version = "1.4", base_commit SHA) ├── environment/ │ └──
Dockerfile \# python:3.12-slim + offline editable click @ cf19179e +
pytest 9.2.0 ├── solution/ │ ├── solve.sh \# Oracle agent entrypoint
applying reference patch │ └── solution.patch \# Ground-truth unified
diff └── tests/ ├── base_commit.txt \# 40-char SHA verification anchor
├── fail_to_pass.json \# Measured new feature test node IDs ├──
pass_to_pass.json \# Measured existing regression test node IDs ├──
test_task_duration_type.py \# Pytest feature test suite ├──
pytest_report.py \# Pytest outcome & import-origin verification plugin
├── grade.py \# Deterministic Harbor reward calculator (writes
reward.txt) └── test.sh \# Anti-tamper container test runner 6. Live
Evaluation Workbench (Deployed on Render)The web workbench is deployed
via the root Dockerfile on Render at
https://click-task-factory.onrender.com (health check: GET
/api/health).Interactive CapabilitiesOverview Tab: Displays live
container status, pinned commit metadata, GitHub Actions Docker CI
links, and the 5-task validation matrix.Task Inspector & Runner Tab:
Inspect every file inside any Harbor package (instruction.md, task.toml,
Dockerfile, solution.patch, tests), execute live nop (0.0), oracle
(1.0), or live mutation attacks inside isolated git worktree checkouts,
and download ready-to-run Harbor .zip packages.Patch Grader Tab: Load
presets (Empty patch → 0.0, Buggy patch → partial reward e.g. 0.9643,
Reference patch → 1.0000) or paste any custom unified diff against src/
to grade it with the real Harbor reward engine.Architecture & Scope Tab:
Queries GET /api/analyzer live (148 public symbols across 17 modules)
and contrasts Round-1 gate rejection
(evidence/live_llm_proposer_proof.md) with Round-2 closed-loop
self-repair.Live Task Factory Tab: Select a Click module (utils.py,
types.py, formatting.py, core.py, decorators.py), choose a preset or
enter a custom feature prompt, and run live generation + bounded
self-repair + Harbor .zip export.Key REST EndpointsMethod &
EndpointDescriptionGET /api/healthContainer health, pinned commit SHA,
active task count, CI run links, and key availabilityGET /api/tasksLists
all 5 validated tasks with f2p, p2p, difficulty, tags, and mutation
scoresGET /api/tasks/{tid}/filesReturns full contents of instruction.md,
task.toml, Dockerfile, solution.patch, and testsGET
/api/tasks/{tid}/downloadStreams a ready-to-run Harbor v0.25.0 .zip
archive of tasks/{tid}/POST /api/tasks/{tid}/run?mode=...Runs real nop,
oracle, or mutate verification in an isolated git worktreePOST
/api/sandbox/evaluateApplies and grades any candidate unified diff
against src/ using tests/grade.pyPOST /api/generate/liveExecutes
closed-loop LLM task generation + self-repair + Harbor .zip cachingGET
/api/analyzerReturns live AST public API map (148 symbols, 17 modules,
21 test files)7. Local Setup & Execution GuidePrerequisitesPython 3.12+
and GitDocker (required only for local harbor run; alternatively, GitHub
Actions runs official Docker validation automatically on push)A. Windows
(PowerShell)PowerShell# 1. Clone this repository git clone
<https://github.com/ajx1tech/click-task-factory.git> cd
click-task-factory

# 2. Create virtual environment and install dependencies

python -m venv .venv ..venv`\Scripts`{=tex}`\Activate`{=tex}.ps1 pip
install -r requirements.txt -r requirements-web.txt "harbor==0.25.\*"
pytest

# 3. Clone pallets/click at the exact pinned base commit (8.5.1)

git clone <https://github.com/pallets/click.git> click git -C click
checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 pip install -e ./click

# 4. Run the CLI demo walkthrough

.`\scripts`{=tex}`\demo`{=tex}.ps1

# 5. (Optional) Configure API keys in .env (gitignored) and launch the local Evaluation Workbench

Set-Content -Path ..env -Value
"GEMINI_API_KEY=your_gemini_key\`nGROQ_API_KEY=your_groq_key" uvicorn
web.app:app --host 127.0.0.1 --port 7860 \# Open <http://127.0.0.1:7860>
B. Linux / macOS (Bash)Bash# 1. Clone and bootstrap environment (clones
click @ cf19179e, creates .venv, installs harbor==0.25.\*) git clone
<https://github.com/ajx1tech/click-task-factory.git> cd
click-task-factory bash scripts/setup.sh source .venv/bin/activate

# 2. Run full factory generation, validation, and token-level mutation suite (\~2 min)

bash scripts/run_all.sh

# 3. Run official Harbor v0.25.0 lint and Docker nop/oracle validation

harbor lint --ignore shared-verifier tasks/\* bash
scripts/harbor_validate.sh

# 4. Launch the Evaluation Workbench locally

pip install -r requirements-web.txt uvicorn web.app:app --host 0.0.0.0
--port 7860 8. Repository LayoutPlaintextclick-task-factory/ ├──
.github/workflows/harbor-validate.yml \# Parallel 5-job Linux Docker
Harbor v0.25.0 CI ├── catalog/ \# Curated feature specifications,
patches, and tests ├── docs/ \# TECHNICAL.md, ROADMAP.md, and
SUBMISSION_FORM.md ├── evidence/ \# validation_report.md/.json &
live_llm_proposer_proof.md/.json ├── factory/ │ ├── analyze.py \# Public
API & test-file AST scanner │ ├── cli.py \# CLI entrypoint (analyze,
propose, generate, validate, all) │ ├── core.py \# Git worktree runner,
validity gate, packager & mutation tester │ ├── grade.py \#
Deterministic Harbor reward grader │ ├── propose.py \# CLI task proposer
(REST + offline stub replay) │ ├── pytest_report.py \# Pytest JSON
reporting & import-path verification plugin │ └── self_repair.py \#
Closed-loop search/replace generator + traceback repair loop ├──
scripts/ \# setup.sh, run_all.sh, harbor_validate.sh, demo.ps1, demo.sh
├── tasks/ \# 5 validated Harbor v0.25.0 task packages ├── web/ │ ├──
app.py \# FastAPI workbench backend (Render Docker entrypoint) │ └──
static/index.html \# 5-tab dark-mode developer console ├── Dockerfile \#
Production container image for Render deployment ├── requirements.txt \#
Core CLI dependencies └── requirements-web.txt \# Web workbench
dependencies 9. Honest Limitations & Engineering
Trade-OffsCatalog-Seeded vs. Live-Generated Tasks: The 5 shipped
packages in tasks/ were authored with AI assistance, committed to
catalog/, and validated end-to-end through both local mutation testing
(42/42 killed) and GitHub Actions Harbor Docker CI (5/5 PASS). Live
on-demand task generation is implemented in factory/self_repair.py and
exposed in the Live Task Factory tab, subject to external LLM API
availability and free-tier rate limits.Pager Tests Excluded from
Regression Suite: tests/test_utils/test_echo_via_pager.py is excluded
from pass_to_pass.json because it requires an interactive host less
binary unavailable in minimal container images.Windows vs. Linux Test
Parity: On native Windows hosts, 49 POSIX/MSYS2-dependent tests in
tests/test_termui.py skip/fail due to terminal emulation differences;
full Linux regression verification (2,373--2,374 tests) executes inside
Docker via GitHub Actions CI and the Render Linux container.Token-Level
Mutation Scope: Mutation testing perturbs operators, constants, and
boolean checks on lines added by solution.patch---providing a strong
empirical test-quality signal rather than formal verification.Target
Repository Scope: The shipped Dockerfile and test-runner templates
target pallets/click (Python / pytest); extending the factory to
colinhacks/zod (TypeScript / vitest) and open-source-parsers/jsoncpp
(C++ / ctest) requires adding language-specific runner templates.10.
Transparency Declaration (Tools & Models Used)Runtime & Infrastructure:
Python 3.12, pytest 9.2.0, Git, Harbor CLI 0.25.0, Docker
(python:3.12-slim), GitHub Actions (ubuntu-latest), and Render (Docker
Web Service).Development Assistance: Antigravity IDE with Gemini and
Claude models was used for codebase scaffolding, Harbor v0.25.0 schema
auditing, and test hardening.Live Pipeline Models:
factory/self_repair.py and factory/propose.py call Google Gemini
(gemini-3.5-flash-lite, gemini-3.6-flash, gemini-3.1-flash-lite,
gemini-3.8-flash) and Groq (openai/gpt-oss-120b, openai/gpt-oss-20b)
REST APIs via environment variables (GEMINI_API_KEY, GROQ_API_KEY). No
credentials are stored in the repository.
