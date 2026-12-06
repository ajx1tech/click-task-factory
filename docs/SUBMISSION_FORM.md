# Text to paste into the submission form

**Challenge:** Coding Task Factory

**Prototype Brief (<1024 chars):**
Click Task Factory: a repeatable pipeline that turns a pinned commit of pallets/click (8.5.1) into Harbor-format feature-development tasks. An LLM (or the committed catalog) proposes instruction + reference patch + tests; a deterministic gate rejects any task unless feature tests FAIL on the base commit, PASS with the reference patch, and 0 of 2373 existing tests regress (fail_to_pass / pass_to_pass are computed by running tests, not hand-written). Packages follow Harbor (instruction.md, solution/, tests/, environment/Dockerfile, task.toml with base_commit). Validation: nop=0.0, oracle=1.0 for all 5 sample tasks (different behaviours: types, option validation, group aliases, default subcommand, JSON helper) plus mutation testing (42/42 mutants killed).

**Technology Stack (<1024 chars):**
Python 3.12, pytest, git worktrees, Harbor 0.25.x + Docker, pallets/click 8.5.1; optional LLM proposer via Anthropic/Gemini REST APIs; Antigravity IDE (Gemini) and Claude used as development assistants (declared).

**GitHub Public Repository Link:** https://github.com/ajx1tech/click-task-factory   (create it, see ROADMAP)

**Demo Video Link:** (upload to YouTube unlisted / Drive "anyone with link")

**Solution deck:** upload `Innodata_Delusional_Solution_Deck.pdf`
