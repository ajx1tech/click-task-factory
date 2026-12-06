# Finish line checklist (do in this order)

1. **Push repo (5 min)**  `cd click-task-factory && git init && git add . && git commit -m "Click Task Factory" &&
   git branch -M main && git remote add origin https://github.com/ajx1tech/click-task-factory.git && git push -u origin main`
   (create the empty PUBLIC repo `click-task-factory` on GitHub first). Do NOT commit the `click/` clone.
2. **Re-run locally (5 min)**  `scripts/setup.sh && scripts/run_all.sh`. Expect `ALL VALID`.
3. **Official Harbor check (10 min, needs Docker running)**  `scripts/harbor_validate.sh`. Expect nop 0.0 / oracle 1.0.
   If a task fails in Docker only: open `harbor_out/<task>-<agent>/.../verifier/pytest.log`, fix, commit.
   Save the rewards output into `evidence/harbor_rewards.txt` and commit.
4. **Record demo (10 min, 3–4 min video)**: screen record terminal. Say/show: (a) task folder tree, (b) `scripts/run_all.sh`
   output, (c) `evidence/validation_report.md`, (d) `cat tasks/group-aliases/instruction.md`, (e) one Harbor nop and oracle run.
   Upload as unlisted YouTube or Drive (anyone with link).
5. **Deck**: upload `Innodata_Delusional_Solution_Deck.pdf`. 6. **Fill the form** from `docs/SUBMISSION_FORM.md`. Submit before 23:59 IST.
