# Validation report

| task | nop reward (expect 0.0) | oracle reward (expect 1.0) | feature tests | regression tests | mutants killed |
|---|---|---|---|---|---|
| duration-type | 0.0 | 1.0 | 28 | 2373 | 15/15 |
| echo-json | 0.0 | 1.0 | 12 | 2373 | 5/5 |
| group-aliases | 0.0 | 1.0 | 10 | 2374 | 5/5 |
| group-default-command | 0.0 | 1.0 | 10 | 2374 | 10/10 |
| option-conflicts-with | 0.0 | 1.0 | 13 | 2373 | 7/7 |

## Surviving mutants (tests did not detect these)

> **Environment note:** Linux (`python:3.12-slim` / Ubuntu) baseline validation reports `nop=0.0`, `oracle=1.0`, `0` regressions across all 2373-2374 `pass_to_pass` tests, and `42/42` mutants killed. Re-running on Windows `.venv` (Python 3.13) confirmed `0` feature tests passing at `nop`, `100%` feature tests passing at `oracle` (`28/28`, `12/12`, `10/10`, `10/10`, `13/13`), and `42/42` mutants killed (with 49 POSIX/MSYS2-dependent `tests/test_termui.py` tests skipped/failing on Windows; official Harbor Docker validation runs on Linux via `.github/workflows/harbor-validate.yml`).
