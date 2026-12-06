import argparse
import json
import pathlib
import sys

from . import core
from .analyze import analyze
from .propose import propose

ROOT = core.ROOT


def main(argv=None):
    ap = argparse.ArgumentParser(prog="factory", description="Click Task Factory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", required=True, help="local clone of pallets/click")
    common.add_argument("--python", default=sys.executable, help="python with the repo deps + pytest")
    common.add_argument("--only", nargs="*")

    sub.add_parser("analyze", parents=[common])
    g = sub.add_parser("generate", parents=[common])
    g.add_argument("--commit", default="8.5.1")
    g.add_argument("--catalog", default=str(ROOT / "catalog"))
    g.add_argument("--out", default=str(ROOT / "tasks"))
    v = sub.add_parser("validate", parents=[common])
    v.add_argument("--tasks", default=str(ROOT / "tasks"))
    v.add_argument("--evidence", default=str(ROOT / "evidence"))
    v.add_argument("--no-mutation", action="store_true")
    a = sub.add_parser("all", parents=[common])
    a.add_argument("--commit", default="8.5.1")
    a.add_argument("--catalog", default=str(ROOT / "catalog"))
    a.add_argument("--out", default=str(ROOT / "tasks"))
    a.add_argument("--evidence", default=str(ROOT / "evidence"))
    p = sub.add_parser("propose", parents=[common])
    p.add_argument("--commit", default="8.5.1")
    p.add_argument("--catalog", default=str(ROOT / "catalog"))
    p.add_argument("--provider", choices=["anthropic", "gemini", "stub"], default="anthropic")
    p.add_argument("--n", type=int, default=5)
    p.add_argument("--replay", help="JSON file for --provider stub")
    args = ap.parse_args(argv)

    if args.cmd == "analyze":
        print(json.dumps(analyze(args.repo), indent=1))
    elif args.cmd == "propose":
        commit = core.resolve_commit(args.repo, args.commit)
        print("proposed:", propose(args.repo, commit, args.catalog, args.provider, args.n, replay=args.replay))
    elif args.cmd in ("generate", "all"):
        summary = core.generate(args.repo, args.commit, args.catalog, args.out, args.python, set(args.only or []))
        print(json.dumps({k: v for k, v in summary.items() if k != "built"}, indent=1))
        if args.cmd == "all":
            validate(args.repo, args.python, args.out, args.evidence, False, args.only)
    elif args.cmd == "validate":
        validate(args.repo, args.python, args.tasks, args.evidence, args.no_mutation, args.only)


def validate(repo, python, tasks, evidence, no_mutation, only):
    ev = pathlib.Path(evidence)
    ev.mkdir(exist_ok=True)
    rows, mut = [], []
    for t in sorted(pathlib.Path(tasks).iterdir()):
        if not (t / "task.toml").exists() or (only and t.name not in only):
            continue
        rec = core.validate_task(t, repo, python)
        print(f"{t.name}: nop={rec['nop']['reward']} oracle={rec['oracle']['reward']}")
        rows.append(rec)
        if not no_mutation:
            m = core.mutation_test(t, repo, python)
            print(f"  mutation: {m['killed']}/{m['mutants']} killed")
            mut.append(m)
    (ev / "validation_report.json").write_text(
        json.dumps({"validation": rows, "mutation": mut}, indent=1), encoding="utf-8", newline="\n"
    )
    lines = ["# Validation report", "", "| task | nop reward (expect 0.0) | oracle reward (expect 1.0) | feature tests | regression tests | mutants killed |", "|---|---|---|---|---|---|"]
    for r in rows:
        m = next((x for x in mut if x["id"] == r["id"]), None)
        mk = f"{m['killed']}/{m['mutants']}" if m else "-"
        lines.append(f"| {r['id']} | {r['nop']['reward']} | {r['oracle']['reward']} | {r['oracle']['f2p_total']} | {r['oracle']['p2p_total']} | {mk} |")
    lines += ["", "## Surviving mutants (tests did not detect these)", ""]
    for m in mut:
        for s in m["survived"]:
            lines.append(f"- `{m['id']}` {s}")
    (ev / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    ok = all(r["nop_ok"] and r["oracle_ok"] for r in rows) and bool(rows)
    print("ALL VALID" if ok else "VALIDATION FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
