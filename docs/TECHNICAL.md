# Technical explanation

## Design decisions
1. **Gate, not generator, is the product.** Anyone can ask an LLM for a feature; the hard part is knowing the task is
   valid. `core.generate` runs the repository's tests in throw-away `git worktree`s of the base commit:
   *nop* (feature tests on the untouched repo) and *oracle* (reference patch applied, full suite). A task is emitted
   only if ≥1 feature test fails at nop, all feature tests pass at oracle, and no previously-passing test regresses.
2. **Test lists are measured, not written.** `fail_to_pass.json` = new tests failing at nop and passing at oracle.
   `pass_to_pass.json` = existing tests passing in two independent baseline runs (flake filter) + guard tests that
   pass in both states. SWE-bench-style naming per the hackathon spec.
3. **Harbor-native verifier.** `tests/test.sh` restores the repo's `tests/` from the base commit, drops agent-added test
   files, copies the feature tests, runs pytest with a tiny JSON-reporting plugin, and `grade.py` writes
   `/logs/verifier/reward.txt` using the hackathon reward rule. Local validation runs this same script.
4. **Variation by construction.** The catalog/proposer is constrained to different modules and rule types
   (type conversion, option validation, group resolution, group control flow, output serialisation). Edge-case
   requirements (precedence, env vs command line, `chain` rejection, no output on error) make tasks differ in behaviour,
   not wording.
5. **Mutation testing as a validity signal.** Operator/constant/`not`/`is` mutants are applied only to lines added by the
   reference patch; a mutant survives only if no feature or guard test fails. Two weak tests were found and fixed this way.

## Assumptions
* Starting repo: `pallets/click` tag 8.5.1 (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), all tests green except host-dependent pager tests.
* None of the generated features exist upstream at that commit (checked by grep of the source and by nop failing).
* Docker image `python:3.12-slim` is equivalent to the local interpreter for the click test-suite.

## Reused components
pallets/click (BSD-3-Clause) as the target; pytest; Harbor task format/CLI; git.

## Models and tools
Antigravity IDE with Gemini and Claude for authoring assistance (declared per rules). Pipeline LLM stage is provider-agnostic
(Anthropic or Gemini REST, key from env); acceptance never depends on the model's claim, only on the gate.

## Known limitations / next steps
Live LLM proposal run + repair loop evidence, Docker/Harbor logs from judge-equivalent machine, zod/jsoncpp runners,
LLM-generated mutants, a web dashboard (currently CLI + markdown/JSON report), baseline agent runs to measure task difficulty.
