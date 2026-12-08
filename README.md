# 🏭 Click Task Factory

## Automated Harbor v0.25.0 Benchmark Generator & Live Evaluation Workbench

[![Innodata AI Hackathon
2026](https://img.shields.io/badge/Innodata_AI_Hackathon_2026-Track_1%20%7C%20Coding_Task_Factory-1565C0?style=for-the-badge)](https://github.com/ajx1tech/click-task-factory)
[![Harbor Official Docker
CI](https://github.com/ajx1tech/click-task-factory/actions/workflows/harbor-validate.yml/badge.svg)](https://github.com/ajx1tech/click-task-factory/actions/workflows/harbor-validate.yml)
[![Live
Workbench](https://img.shields.io/badge/Live_Demo-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://click-task-factory.onrender.com)
[![Harbor
CLI](https://img.shields.io/badge/Harbor_CLI-v0.25.0%20%7C%20Schema_1.4-22D3EE?style=for-the-badge)](https://www.harborframework.com/)
[![Target
Repository](https://img.shields.io/badge/Target_Repo-pallets%2Fclick%20%40%208.5.1-FB923C?style=for-the-badge&logo=python&logoColor=white)](https://github.com/pallets/click/tree/cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)

**Team:** `delusional` · **Team Leader:** Ajit Sharma

  -----------------------------------------------------------------------------------------------------------------------------
  Resource                            Link
  ----------------------------------- -----------------------------------------------------------------------------------------
  Live Evaluation Workbench           https://click-task-factory.onrender.com

  GitHub Repository                   https://github.com/ajx1tech/click-task-factory

  Walkthrough Video & Proof Archive   [Google Drive Demo
                                      Folder](https://drive.google.com/drive/folders/1MUPT4MX6vydNBQABaeDn56MWTITip6yS)

  Target Codebase                     [`pallets/click`
                                      v8.5.1](https://github.com/pallets/click/tree/cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)
  -----------------------------------------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## 1. Executive Summary

Static coding benchmarks can suffer from training-data contamination,
manual curation bottlenecks, and weak tests that either pass without a
fix or fail to detect incorrect implementations.

**Click Task Factory** addresses Track 1 --- Coding Task Factory --- of
the **Innodata AI Hackathon 2026**. It is a repeatable, proof-first
pipeline that analyzes a pinned codebase, proposes new feature tasks,
packages them in the Harbor format, and validates each task against
explicit behavioral and regression-test contracts.

The factory starts from the verified, unmodified `pallets/click` v8.5.1
commit:

``` text
cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
```

### What the factory does

1.  **Analyzes the repository.** Builds a static API map covering 148
    public symbols across 17 modules and identifies 21 test files.
2.  **Creates distinct feature tasks.** Uses curated specifications or
    live LLM proposals to produce feature-development tasks across
    separate behavioral areas.
3.  **Packages tasks for Harbor.** Generates self-contained task
    directories using Harbor CLI v0.25.0 and schema version 1.4.
4.  **Applies deterministic quality gates.** Checks that feature tests
    fail on the untouched baseline, pass with the reference patch, and
    do not introduce regressions.
5.  **Measures test strength.** Runs token-level mutation testing
    against the reference patch; the shipped tasks killed 42 of 42
    generated mutants.
6.  **Provides a live workbench.** Exposes task inspection, patch
    grading, verification, and live task generation through a FastAPI
    application deployed on Render.

### Track 1 evaluation alignment

  ------------------------------------------------------------------------
  Judging criterion                           Weight Evidence in this
                                                     project
  --------------------- ---------------------------- ---------------------
  Working & repeatable                           25% Single-command CLI,
  implementation                                     parallel GitHub
                                                     Actions Docker
                                                     validation, and
                                                     bounded LLM
                                                     self-repair

  Validation evidence                            25% Measured
                                                     `fail_to_pass` and
                                                     `pass_to_pass` lists,
                                                     `nop` / `oracle`
                                                     reward checks,
                                                     regression checks,
                                                     and 42/42 mutation
                                                     kills

  Meaningful task                                20% Five distinct
  variation                                          features across Click
                                                     types, options,
                                                     groups, and utilities

  Originality &                                  15% Source-grounded patch
  engineering judgment                               synthesis,
                                                     traceback-driven
                                                     repair, anti-tamper
                                                     test resets, and
                                                     cloud credential
                                                     isolation

  Practical impact &                             15% Public live
  communication                                      workbench,
                                                     downloadable Harbor
                                                     packages, and
                                                     documented
                                                     limitations
  ------------------------------------------------------------------------

------------------------------------------------------------------------

## 2. System Architecture

The system is organized into three stages: **inputs**, the **Python
factory pipeline**, and **verified outputs**. The deterministic
validation gate is the control point: a proposed task is packaged only
after it satisfies the required checks.

### Architecture diagram

``` mermaid
flowchart TB
    subgraph INPUTS["1 · Inputs"]
        REPO["Pinned repository<br/>pallets/click · v8.5.1<br/>Commit cf19179e…"]
        SPECS["Curated task specifications<br/>catalog/"]
        LLM["Live LLM proposal<br/>Gemini / Groq"]
    end

    subgraph FACTORY["2 · Python Factory Core · factory/"]
        ANALYZE["analyze.py<br/>AST-based API and test map<br/>148 symbols · 17 modules · 21 test files"]
        PROPOSE["propose.py<br/>Task proposal and feature selection"]
        REPAIR["self_repair.py<br/>Search/replace patch synthesis<br/>Traceback-guided repair · up to 3 rounds"]
        GATE["core.py · Deterministic validity gate<br/>Patch applies → nop fails → oracle passes<br/>Existing regression tests remain green"]
        MUTATE["core.py · Mutation testing<br/>Mutate added code and rerun feature tests"]
        PACKAGE["Harbor packager<br/>instruction.md · task.toml · Dockerfile<br/>solution/ · tests/"]
    end

    subgraph OUTPUTS["3 · Verified outputs and delivery"]
        TASKS["tasks/<task-id>/<br/>Harbor v0.25.0 · schema 1.4"]
        CI["GitHub Actions<br/>Parallel Linux Docker validation"]
        WEB["Render Live Workbench<br/>FastAPI · task runner · patch grader"]
        EVIDENCE["Evidence archive<br/>Validation reports · LLM proof"]
    end

    REPO --> ANALYZE
    SPECS --> PROPOSE
    LLM --> PROPOSE
    ANALYZE --> PROPOSE
    PROPOSE --> REPAIR
    REPAIR --> GATE
    GATE -- "Failure: exact error feedback" --> REPAIR
    GATE -- "Pass" --> MUTATE
    MUTATE --> PACKAGE
    PACKAGE --> TASKS
    TASKS --> CI
    TASKS --> WEB
    GATE --> EVIDENCE
    MUTATE --> EVIDENCE
    CI --> EVIDENCE
```

### Pipeline lifecycle

  -----------------------------------------------------------------------
  Stage                   Operation               Result
  ----------------------- ----------------------- -----------------------
  1\. Pin                 Check out the exact     Reproducible source
                          Click base commit       baseline

  2\. Analyze             Scan Python ASTs for    Repository map for
                          public API and test     proposal grounding
                          structure               

  3\. Propose             Select a curated        Candidate feature task
                          specification or        
                          request a live LLM      
                          proposal                

  4\. Synthesize          Generate                Patch aligned with the
                          source-grounded         actual base files
                          search/replace edits;   
                          create a patch in an    
                          isolated Git worktree   

  5\. Repair              Run compile and test    Corrected candidate or
                          checks; feed exact      rejection
                          errors back for bounded 
                          repair                  

  6\. Gate                Check patch             Deterministic
                          applicability, baseline accept/reject decision
                          feature failure, oracle 
                          feature success, and    
                          regression stability    

  7\. Mutate              Perturb operators,      Test-strength evidence
                          constants, and boolean  
                          logic in added code     

  8\. Package             Generate Harbor         Harbor task package
                          metadata, environment,  
                          solution, and test      
                          files                   

  9\. Validate & publish  Run Docker CI and       Downloadable packages
                          expose tasks through    and evidence
                          the workbench           
  -----------------------------------------------------------------------

**Core acceptance contract**

-   `nop` reward must be `0.0`: the feature tests must fail on the
    unmodified baseline.
-   `oracle` reward must be `1.0`: the reference solution must pass the
    feature tests and regression suite.
-   Existing regression tests must remain green.
-   Mutation testing measures whether feature tests detect deliberately
    broken variants.

------------------------------------------------------------------------

## 3. Key Engineering Innovations

### 3.1 Closed-loop, source-grounded task generation

**Implementation:** `factory/self_repair.py`

Raw unified diffs from language models can fail because generated line
numbers or patch context do not match the repository. The project
records an example of this failure in
`evidence/live_llm_proposer_proof.md`.

The self-repair pipeline instead:

1.  Reads the actual target source files from the pinned checkout.
2.  Requests verbatim search/replace blocks from the model.
3.  Synthesizes a patch using `git diff` inside an isolated Git
    worktree.
4.  Runs `py_compile`, baseline feature tests (`nop`),
    reference-solution tests (`oracle`), and regression checks.
5.  Sends exact pytest tracebacks back to the model for up to three
    repair rounds.
6.  Exports a Harbor package only when the deterministic gate accepts
    it.

### 3.2 Empirically measured test contracts

**Implementation:** `factory/pytest_report.py`

The factory does not rely solely on manually assembled test-node lists.
It executes pytest with a custom JSON reporting plugin to measure:

-   `fail_to_pass.json`: tests that represent the new feature and should
    fail before the fix.
-   `pass_to_pass.json`: existing regression tests that should continue
    passing.

The baseline suite is run twice to filter flaky results, and the
reference patch is then tested against the measured contract.

### 3.3 Anti-tamper grading harness

**Implementation:** `tests/test.sh`, `factory/grade.py`

Before evaluation, the test runner restores the test directory to the
pinned base commit:

``` bash
git checkout -q "$BASE_COMMIT" -- tests
git clean -fdq -- tests
```

This prevents an evaluated agent from modifying existing tests to
manipulate its score. The grader applies the Harbor reward contract:

-   `0.0` when a regression test fails.
-   `1.0` when all feature and regression tests pass.
-   Otherwise, the passed-feature fraction is used.

### 3.4 Token-level reference-patch mutation testing

**Implementation:** `factory/core.py`

The mutation engine alters operators, constants, and boolean logic
(`not` / `is`) on lines introduced by the reference patch, then reruns
the feature tests against each mutant.

During development, mutation testing exposed weak assertions that were
subsequently strengthened. The shipped task set achieved **42/42 mutants
killed**.

### 3.5 Hardened cloud evaluation sandbox

**Implementation:** `web/app.py`

In the deployed Render container, `GEMINI_API_KEY` and `GROQ_API_KEY`
are removed from `os.environ` at startup and retained in in-memory
storage. This is intended to prevent untrusted candidate patches
executed by pytest subprocesses from reading provider credentials.

Candidate patches are restricted to `src/` paths and executed in
ephemeral Git worktree checkouts.

------------------------------------------------------------------------

## 4. Technology Stack

  -----------------------------------------------------------------------
  Area                    Technology              Role
  ----------------------- ----------------------- -----------------------
  Core language           Python 3.12             Factory, analyzer,
                                                  orchestration, mutation
                                                  engine, and grader

  Benchmark interface     Harbor CLI 0.25.0       Task packaging,
                                                  linting, and execution

  Target codebase         `pallets/click` v8.5.1  Pinned Python
                                                  repository under test

  Test framework          pytest 9.2.0            Feature and regression
                                                  test execution

  Version control         Git                     Pinned commits,
                                                  isolated worktrees,
                                                  patch synthesis, and
                                                  test restoration

  Containers              Docker ·                Reproducible Linux task
                          `python:3.12-slim`      execution

  CI                      GitHub Actions          Parallel Harbor Docker
                                                  validation

  Web backend             FastAPI                 Live evaluation
                                                  workbench and REST API

  Web frontend            HTML, CSS, JavaScript   Five-tab developer
                                                  console

  Cloud hosting           Render                  Production Docker web
                                                  service

  LLM providers           Google Gemini and Groq  Live task proposal and
                                                  repair
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 5. Validated Harbor Task Packages

All five shipped tasks use the same pinned base commit:

``` text
cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
```

Each task introduces a feature verified as absent from the base revision
and targets a distinct behavioral mechanism.

### Task matrix

  ----------------------------------------------------------------------------------------------------------------------
  Task ID                   Target area            Feature introduced      Feature Regression tests     Mutants Harbor
                                                                             tests                       killed Docker
                                                                                                                CI
  ------------------------- ---------------------- ------------------- ----------- ---------------- ----------- --------
  `duration-type`           `src/click/types.py`   `click.DURATION`             28            2,373       15/15 PASS
                                                   parameter type;                                              
                                                   parses values such                                           
                                                   as `1h30m` into                                              
                                                   `timedelta`, with                                            
                                                   bounds and error                                             
                                                   handling                                                     

  `option-conflicts-with`   `src/click/core.py` ·  Mutually exclusive           13            2,373         7/7 PASS
                            `Option`               `conflicts_with`                                             
                                                   option rules and                                             
                                                   CLI conflict                                                 
                                                   semantics                                                    

  `group-aliases`           `src/click/core.py` ·  Multi-alias                  10            2,374         5/5 PASS
                            `Group`                subcommand routing,                                          
                                                   lookup precedence,                                           
                                                   help output, and                                             
                                                   canonical                                                    
                                                   `info_name`                                                  

  `group-default-command`   `src/click/core.py` ·  Fallback                     10            2,374       10/10 PASS
                            `Group`                `default_command`                                            
                                                   execution; rejects                                           
                                                   use with                                                     
                                                   `chain=True`                                                 

  `echo-json`               `src/click/utils.py`   `click.echo_json`            12            2,373         5/5 PASS
                                                   keyword-only                                                 
                                                   structured JSON                                              
                                                   output helper                                                
                                                   (`indent`,                                                   
                                                   `sort_keys`, `err`)                                          

  **Aggregate**             **4 core modules**     **5 distinct             **73**   **2,373--2,374   **42/42** **5/5
                                                   feature behaviors**                   per task**             PASS**
  ----------------------------------------------------------------------------------------------------------------------

### Validation reward contract

  Task                        `nop` reward (expected 0.0)   `oracle` reward (expected 1.0)
  ------------------------- ----------------------------- --------------------------------
  `duration-type`                                     0.0                              1.0
  `echo-json`                                         0.0                              1.0
  `group-aliases`                                     0.0                              1.0
  `group-default-command`                             0.0                              1.0
  `option-conflicts-with`                             0.0                              1.0

**Overall evidence:** all five packages passed official Harbor Docker
CI; the reference patches achieved the expected oracle reward; the no-op
baseline achieved the expected zero reward; and 42/42 generated mutants
were killed.

Detailed reports are stored in `evidence/validation_report.md` and
`evidence/validation_report.json`.

### Harbor task package structure

Each task is self-contained. A representative package looks like this:

``` text
tasks/duration-type/
├── instruction.md
├── task.toml
├── environment/
│   └── Dockerfile
├── solution/
│   ├── solve.sh
│   └── solution.patch
└── tests/
    ├── base_commit.txt
    ├── fail_to_pass.json
    ├── pass_to_pass.json
    ├── test_task_duration_type.py
    ├── pytest_report.py
    ├── grade.py
    └── test.sh
```

  -----------------------------------------------------------------------
  File                                Purpose
  ----------------------------------- -----------------------------------
  `instruction.md`                    Problem specification presented to
                                      the evaluated agent

  `task.toml`                         Harbor metadata, schema version,
                                      base commit, and timeouts

  `environment/Dockerfile`            Reproducible task environment

  `solution/solve.sh`                 Oracle/reference solution
                                      entrypoint

  `solution/solution.patch`           Ground-truth implementation patch

  `tests/base_commit.txt`             Pinned 40-character commit SHA

  `tests/fail_to_pass.json`           Measured feature test node IDs

  `tests/pass_to_pass.json`           Measured regression test node IDs

  `tests/test_task_*.py`              Feature-specific pytest suite

  `tests/pytest_report.py`            Pytest result and import-origin
                                      reporting

  `tests/grade.py`                    Deterministic Harbor reward
                                      calculation

  `tests/test.sh`                     Container test runner and
                                      anti-tamper reset
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 6. Live Evaluation Workbench

The workbench is deployed as a Docker service on Render:

**https://click-task-factory.onrender.com**

Health check: `GET /api/health`

### Workbench capabilities

  -----------------------------------------------------------------------
  Tab / area                          Capabilities
  ----------------------------------- -----------------------------------
  **Overview**                        Live container status, pinned
                                      commit metadata, GitHub Actions
                                      links, and the five-task validation
                                      matrix

  **Task Inspector & Runner**         Inspect package files; execute
                                      `nop`, `oracle`, or mutation
                                      verification in isolated worktrees;
                                      download Harbor `.zip` packages

  **Patch Grader**                    Grade preset or custom unified
                                      diffs using the Harbor reward
                                      engine

  **Architecture & Scope**            Inspect the live AST API map and
                                      compare the initial LLM proposal
                                      rejection with the later
                                      self-repair design

  **Live Task Factory**               Select a Click module, provide a
                                      feature prompt, run live generation
                                      and bounded self-repair, and export
                                      a Harbor package
  -----------------------------------------------------------------------

### REST API

  --------------------------------------------------------------------------
  Method & endpoint                      Description
  -------------------------------------- -----------------------------------
  `GET /api/health`                      Container health, pinned commit
                                         SHA, active task count, CI links,
                                         and key availability

  `GET /api/tasks`                       Lists the five validated tasks and
                                         their test/mutation metadata

  `GET /api/tasks/{tid}/files`           Returns task files, including
                                         instructions, metadata, Dockerfile,
                                         patch, and tests

  `GET /api/tasks/{tid}/download`        Downloads a Harbor v0.25.0 ZIP
                                         archive

  `POST /api/tasks/{tid}/run?mode=...`   Runs `nop`, `oracle`, or `mutate`
                                         verification in an isolated
                                         worktree

  `POST /api/sandbox/evaluate`           Applies and grades a candidate
                                         unified diff against `src/`

  `POST /api/generate/live`              Runs live LLM generation, bounded
                                         self-repair, and Harbor ZIP caching

  `GET /api/analyzer`                    Returns the AST-derived API map:
                                         148 public symbols, 17 modules, and
                                         21 test files
  --------------------------------------------------------------------------

------------------------------------------------------------------------

## 7. Local Setup & Execution

### Prerequisites

-   Python 3.12+
-   Git
-   Docker (required for local Harbor Docker execution)
-   Provider API keys only if you want to use live LLM proposal and
    repair

### A. Windows · PowerShell

``` powershell
# 1. Clone the factory repository
git clone https://github.com/ajx1tech/click-task-factory.git
cd click-task-factory

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt -r requirements-web.txt "harbor==0.25.*"
pytest

# 4. Clone Click and check out the exact baseline
git clone https://github.com/pallets/click.git click
git -C click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
pip install -e ./click

# 5. Run the demo walkthrough
.\scripts\demo.ps1
```

To launch the local workbench, create a `.env` file in the repository
root with your own provider keys:

``` dotenv
GEMINI_API_KEY=your_gemini_key
GROQ_API_KEY=your_groq_key
```

Then start the web application:

``` powershell
uvicorn web.app:app --host 127.0.0.1 --port 7860
```

Open http://127.0.0.1:7860 in your browser.

### B. Linux / macOS · Bash

``` bash
# 1. Clone and bootstrap the environment
git clone https://github.com/ajx1tech/click-task-factory.git
cd click-task-factory
bash scripts/setup.sh
source .venv/bin/activate

# 2. Run generation, validation, and mutation testing
bash scripts/run_all.sh

# 3. Run Harbor lint and Docker nop/oracle validation
harbor lint --ignore shared-verifier tasks/*
bash scripts/harbor_validate.sh

# 4. Launch the local Evaluation Workbench
pip install -r requirements-web.txt
uvicorn web.app:app --host 0.0.0.0 --port 7860
```

The official GitHub Actions workflow also runs Harbor validation in
Linux Docker containers on pushes and pull requests.

------------------------------------------------------------------------

## 8. Repository Layout

``` text
click-task-factory/
├── .github/
│   └── workflows/
│       └── harbor-validate.yml   # Parallel Linux Docker Harbor CI
├── catalog/                      # Curated feature specifications, patches, tests
├── docs/                          # TECHNICAL.md, ROADMAP.md, SUBMISSION_FORM.md
├── evidence/                      # Validation reports and live LLM proof
├── factory/
│   ├── analyze.py                 # Public API and test-file AST scanner
│   ├── cli.py                     # CLI: analyze, propose, generate, validate, all
│   ├── core.py                    # Worktree runner, validity gate, packager, mutator
│   ├── grade.py                   # Deterministic Harbor reward grader
│   ├── propose.py                 # LLM task proposer and offline stub replay
│   ├── pytest_report.py           # JSON test reporting and import-path checks
│   └── self_repair.py             # Search/replace synthesis and traceback repair
├── scripts/
│   ├── setup.sh
│   ├── run_all.sh
│   ├── harbor_validate.sh
│   ├── demo.ps1
│   └── demo.sh
├── tasks/                         # Five validated Harbor task packages
├── web/
│   ├── app.py                     # FastAPI workbench backend
│   └── static/
│       └── index.html             # Five-tab developer console
├── Dockerfile                     # Render production container
├── requirements.txt               # Core CLI dependencies
└── requirements-web.txt           # Web workbench dependencies
```

------------------------------------------------------------------------

## 9. Evidence & Reproducibility

The repository includes evidence artifacts for the validation and
live-proposal workflows:

  -----------------------------------------------------------------------------
  Artifact                                  What it demonstrates
  ----------------------------------------- -----------------------------------
  `evidence/validation_report.md`           Per-task no-op/oracle rewards,
                                            feature and regression test counts,
                                            and mutation results

  `evidence/validation_report.json`         Machine-readable validation report

  `evidence/live_llm_proposer_proof.md`     Live Gemini proposal, generated
                                            instruction and patch, and
                                            deterministic gate result

  `evidence/live_llm_proposer_proof.json`   Machine-readable live proposer
                                            evidence

  `.github/workflows/harbor-validate.yml`   Official Linux Docker validation
                                            workflow
  -----------------------------------------------------------------------------

### Live Gemini proposer proof

The recorded live proposal used the Gemini provider chain and proposed a
new task, `help-formatter-sections`, for Click's `HelpFormatter`. The
deterministic gate rejected the candidate because the generated patch
did not apply to the pinned source and the generated test contained a
Python syntax error.

This is an important part of the proof: the LLM proposal was not
accepted merely because it was generated. The deterministic gate
prevented an invalid task from entering the shipped `tasks/` set.

See
[`evidence/live_llm_proposer_proof.md`](evidence/live_llm_proposer_proof.md)
for the full proposal and exact failure output.

------------------------------------------------------------------------

## 10. Honest Limitations & Engineering Trade-offs

-   **Catalog-seeded versus live-generated tasks:** The five shipped
    packages were authored with AI assistance, committed to `catalog/`,
    and validated end-to-end. Live on-demand generation is implemented
    in `factory/self_repair.py` and exposed in the Live Task Factory
    tab; it depends on external LLM availability and provider rate
    limits.
-   **Pager test exclusion:** `tests/test_utils/test_echo_via_pager.py`
    is excluded from the regression list because it requires an
    interactive host `less` binary that is unavailable in minimal
    container images.
-   **Windows/Linux test parity:** On native Windows, 49
    POSIX/MSYS2-dependent tests in `tests/test_termui.py` may skip or
    fail because of terminal emulation differences. Full Linux
    regression validation (2,373--2,374 tests) runs in Docker through
    GitHub Actions and the Render Linux container.
-   **Mutation-testing scope:** Mutation testing changes operators,
    constants, and boolean checks on lines added by `solution.patch`. It
    provides an empirical test-quality signal; it is not a formal proof
    of correctness.
-   **Target repository scope:** The shipped Dockerfile and test-runner
    templates target Python/pytest projects, specifically
    `pallets/click`. Supporting repositories such as `colinhacks/zod`
    (TypeScript/vitest) or `open-source-parsers/jsoncpp` (C++/ctest)
    would require language-specific runner templates.

------------------------------------------------------------------------

## 11. Tools, Models & Transparency

### Runtime and infrastructure

-   Python 3.12
-   pytest 9.2.0
-   Git
-   Harbor CLI 0.25.0
-   Docker (`python:3.12-slim`)
-   GitHub Actions (`ubuntu-latest`)
-   Render Docker Web Service

### Development assistance

Antigravity IDE with Gemini and Claude models was used for codebase
scaffolding, Harbor v0.25.0 schema auditing, and test hardening.

### Live pipeline model providers

The proposal and self-repair pipeline can call Google Gemini models:

-   `gemini-3.5-flash-lite`
-   `gemini-3.6-flash`
-   `gemini-3.1-flash-lite`
-   `gemini-3.8-flash`

It can also call Groq-hosted models:

-   `openai/gpt-oss-120b`
-   `openai/gpt-oss-20b`

Provider access is configured through `GEMINI_API_KEY` and
`GROQ_API_KEY`. **API credentials are not stored in the repository.**

------------------------------------------------------------------------

## License

The target `pallets/click` codebase is identified as BSD-3-Clause in the
task metadata. Refer to the repository's own license files for the
licensing terms applicable to this project and its generated artifacts.
