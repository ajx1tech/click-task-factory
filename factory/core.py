"""Core of the factory: repo preparation, test execution, packaging, validation, mutation."""
from __future__ import annotations

import ast
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import tokenize

from .grade import compute_reward

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLUGIN_DIR = pathlib.Path(__file__).resolve().parent
# Tests whose result depends on the host (needs the `less` binary), never used as regression guards.
IGNORE = ["tests/test_utils/test_echo_via_pager.py"]


def sh(cmd, cwd=None, env=None, check=True):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))}\n{p.stdout}\n{p.stderr}")
    return p


# ------------------------------------------------------------------ repository
def resolve_commit(repo, ref):
    return sh(["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=repo).stdout.strip()


def upstream_url(repo):
    return sh(["git", "remote", "get-url", "origin"], cwd=repo, check=False).stdout.strip()


class Worktree:
    """Throw-away checkout of the base commit, so the user's clone is never modified."""

    def __init__(self, repo, commit):
        self.repo, self.commit = pathlib.Path(repo).resolve(), commit
        self.path = None

    def __enter__(self):
        base = ROOT / ".work"
        base.mkdir(exist_ok=True)
        self.path = pathlib.Path(tempfile.mkdtemp(dir=base))
        sh(["git", "worktree", "add", "-q", "--detach", str(self.path), self.commit], cwd=self.repo)
        return self.path

    def __exit__(self, *exc):
        sh(["git", "worktree", "remove", "--force", str(self.path)], cwd=self.repo, check=False)
        shutil.rmtree(self.path, ignore_errors=True)


def run_pytest(tree, files=None, python=sys.executable, extra=()):
    """Run pytest inside `tree` against that tree's own src/. Returns {node_id: outcome}."""
    tree = pathlib.Path(tree)
    out = tree / ".ctf_results.json"
    out.unlink(missing_ok=True)
    env = dict(os.environ, CTF_RESULTS=str(out),
               PYTHONPATH=os.pathsep.join([str(tree / "src"), str(PLUGIN_DIR), os.environ.get("PYTHONPATH", "")]))
    cmd = [python, "-m", "pytest", "-p", "pytest_report", "-q", "-p", "no:cacheprovider",
           "--tb=no", "-o", "addopts=-m 'not stress'", *extra]
    if files:
        cmd += list(files)
    else:
        cmd += [f"--ignore={i}" for i in IGNORE]
    sh(cmd, cwd=tree, env=env, check=False)
    res = json.loads(out.read_text()) if out.exists() else {}
    click_file = res.pop("__click_file__", "")
    if click_file == "IMPORT_FAILED":
        return {}  # e.g. a mutant that breaks `import click`: counts as killed
    if click_file and not pathlib.Path(click_file).resolve().is_relative_to(tree.resolve()):
        raise RuntimeError(f"tests imported click from {click_file}, not from {tree}/src")
    return res


def baseline_passing(repo, commit, python, runs=2):
    """Existing tests that pass at the base commit in every one of `runs` runs (flake filter)."""
    stable = None
    for _ in range(runs):
        with Worktree(repo, commit) as wt:
            res = run_pytest(wt, python=python)
        ok = {n for n, o in res.items() if o == "passed"}
        stable = ok if stable is None else stable & ok
    return sorted(stable)


# ------------------------------------------------------------------ packaging
DOCKERFILE = """FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# Starting repository version: {repo} @ {base_commit} ({tag})
RUN git clone {url} /app && git checkout --quiet {base_commit}
RUN pip install --no-cache-dir -e . pytest==9.2.0
"""

TEST_SH = """#!/bin/bash
# Verifier. Reward: 0.0 if any regression test fails, else share of passing feature tests.
set -uo pipefail
REPO_DIR="${REPO_DIR:-/app}"
LOG_DIR="${LOG_DIR:-/logs/verifier}"
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
BASE_COMMIT="$(cat "$TESTS_DIR/base_commit.txt")"
mkdir -p "$LOG_DIR"
echo 0.0 > "$LOG_DIR/reward.txt"
cd "$REPO_DIR" || exit 0

# Anti-tamper: restore the repository's own tests, drop anything the agent added under tests/.
git checkout -q "$BASE_COMMIT" -- tests && git clean -fdq -- tests
cp "$TESTS_DIR"/test_task_*.py tests/

export CTF_RESULTS="$LOG_DIR/results.json"
rm -f "$CTF_RESULTS"
PYTHONPATH="$TESTS_DIR:${PYTHONPATH:-}" python -m pytest -p pytest_report -q \\
  -p no:cacheprovider --tb=short -o "addopts=-m 'not stress'" \\
  --ignore=tests/test_utils/test_echo_via_pager.py tests > "$LOG_DIR/pytest.log" 2>&1

python "$TESTS_DIR/grade.py" --results "$CTF_RESULTS" \\
  --f2p "$TESTS_DIR/fail_to_pass.json" --p2p "$TESTS_DIR/pass_to_pass.json" --out "$LOG_DIR"
exit 0
"""

SOLVE_SH = """#!/bin/bash
# Reference solution: applies the oracle patch to the repository at the base commit.
set -euo pipefail
cd "${REPO_DIR:-/app}"
git apply "$(cd "$(dirname "$0")" && pwd)/solution.patch"
"""

TASK_TOML = """schema_version = "1.4"

[metadata]
author_name = "{author}"
difficulty = "{difficulty}"
category = "feature-development"
tags = {tags}
repo = "{repo}"
repo_url = "{url}"
base_commit = "{base_commit}"
base_tag = "{tag}"
license = "{license}"
task_id = "{id}"
generator = "click-task-factory {version}"

[verifier]
timeout_sec = 600.0

[agent]
timeout_sec = 1800.0

[environment]
build_timeout_sec = 900.0
cpus = 1
memory_mb = 2048
storage_mb = 10240
network_mode = "public"
"""


def _write_lf(path: pathlib.Path, text: str) -> None:
    """Write text with Unix LF line endings regardless of host OS."""
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def write_package(out, spec, cat_dir, base_commit, tag, f2p, p2p, meta):
    from . import __version__
    d = pathlib.Path(out) / spec["id"]
    if d.exists():
        shutil.rmtree(d)
    for sub in ("environment", "solution", "tests"):
        (d / sub).mkdir(parents=True)
    cat = pathlib.Path(cat_dir) / spec["id"]
    _write_lf(d / "instruction.md", (cat / "instruction.md").read_text(encoding="utf-8"))
    _write_lf(d / "solution" / "solution.patch", (cat / "solution.patch").read_text(encoding="utf-8"))
    _write_lf(d / "solution" / "solve.sh", SOLVE_SH)
    _write_lf(d / "environment" / "Dockerfile", DOCKERFILE.format(base_commit=base_commit, tag=tag, **meta))
    t = d / "tests"
    for f in cat.glob("test_task_*.py"):
        _write_lf(t / f.name, f.read_text(encoding="utf-8"))
    _write_lf(t / "pytest_report.py", (PLUGIN_DIR / "pytest_report.py").read_text(encoding="utf-8"))
    _write_lf(t / "grade.py", (PLUGIN_DIR / "grade.py").read_text(encoding="utf-8"))
    _write_lf(t / "test.sh", TEST_SH)
    _write_lf(t / "base_commit.txt", base_commit + "\n")
    _write_lf(t / "fail_to_pass.json", json.dumps(f2p, indent=1) + "\n")
    _write_lf(t / "pass_to_pass.json", json.dumps(p2p, indent=1) + "\n")
    _write_lf(d / "task.toml", TASK_TOML.format(
        author=meta["author"], difficulty=spec.get("difficulty", "medium"),
        tags=json.dumps(spec.get("tags", [])), base_commit=base_commit, tag=tag,
        id=spec["id"], version=__version__, license=meta["license"], repo=meta["repo"], url=meta["url"]))
    for s in (d / "solution" / "solve.sh", t / "test.sh"):
        s.chmod(0o755)
    return d


def generate(repo, ref, catalog, out, python, only=None, meta=None, log=print):
    """Build every catalog task into a Harbor package. Rejects tasks that are not valid."""
    commit = resolve_commit(repo, ref)
    meta = {"repo": "pallets/click", "url": "https://github.com/pallets/click",
            "license": "BSD-3-Clause", "author": "click-task-factory", **(meta or {})}
    log(f"base commit {commit} ({ref})")
    p2p_existing = baseline_passing(repo, commit, python)
    log(f"baseline: {len(p2p_existing)} existing tests pass reproducibly")
    built, rejected = [], []
    for spec_path in sorted(pathlib.Path(catalog).glob("*/spec.json")):
        spec = json.loads(spec_path.read_text())
        if only and spec["id"] not in only:
            continue
        cat = spec_path.parent
        try:
            with Worktree(repo, commit) as wt:  # nop: feature tests on untouched repo
                feat = [f.name for f in cat.glob("test_task_*.py")]
                for f in feat:
                    shutil.copy(cat / f, wt / "tests" / f)
                nop = run_pytest(wt, files=[f"tests/{f}" for f in feat], python=python)
            with Worktree(repo, commit) as wt:  # oracle: apply reference patch, run everything
                sh(["git", "apply", "--check", str(cat / "solution.patch")], cwd=wt)
                sh(["git", "apply", str(cat / "solution.patch")], cwd=wt)
                for f in feat:
                    shutil.copy(cat / f, wt / "tests" / f)
                oracle = run_pytest(wt, python=python)
            new_ids = [n for n in oracle if any(n.startswith(f"tests/{f}") for f in feat)]
            f2p = sorted(n for n in new_ids if oracle[n] == "passed" and nop.get(n) != "passed")
            guard = sorted(n for n in new_ids if oracle[n] == "passed" and nop.get(n) == "passed")
            regress = [n for n in p2p_existing if oracle.get(n) != "passed"]
            bad_new = [n for n in new_ids if oracle[n] != "passed"]
            if not f2p:
                raise ValueError("no fail-to-pass tests: feature tests do not detect the missing feature")
            if regress:
                raise ValueError(f"reference solution breaks {len(regress)} existing tests, e.g. {regress[:3]}")
            if bad_new:
                raise ValueError(f"feature tests fail with the reference solution: {bad_new[:3]}")
            d = write_package(out, spec, catalog, commit, ref, f2p, sorted(p2p_existing + guard), meta)
            log(f"  built {spec['id']}: f2p={len(f2p)} p2p={len(p2p_existing) + len(guard)}")
            built.append(str(d))
        except Exception as exc:  # a rejected task is a normal factory outcome
            log(f"  REJECTED {spec['id']}: {exc}")
            rejected.append({"id": spec["id"], "reason": str(exc)})
    return {"base_commit": commit, "built": built, "rejected": rejected}


# ------------------------------------------------------------------ validation (nop / oracle)
def run_verifier(task_dir, tree, python, apply_solution):
    """Run the package's real tests/test.sh (and solve.sh for oracle) against a checkout."""
    task_dir = pathlib.Path(task_dir).resolve()
    tree = pathlib.Path(tree).resolve()
    log_dir = pathlib.Path(tempfile.mkdtemp())
    try:
        if os.name == "nt":
            # Windows host fallback (Docker/Linux runs the actual bash scripts in Harbor CI).
            tests_dir = task_dir / "tests"
            base_commit = (tests_dir / "base_commit.txt").read_text(encoding="utf-8").strip()
            if apply_solution:
                sh(["git", "apply", str(task_dir / "solution" / "solution.patch")], cwd=tree)
            sh(["git", "checkout", "-q", base_commit, "--", "tests"], cwd=tree)
            sh(["git", "clean", "-fdq", "--", "tests"], cwd=tree)
            for f in tests_dir.glob("test_task_*.py"):
                shutil.copy(f, tree / "tests" / f.name)
            results_file = log_dir / "results.json"
            env = dict(
                os.environ,
                CTF_RESULTS=str(results_file),
                PYTHONDONTWRITEBYTECODE="1",
                PYTHONPATH=os.pathsep.join([str(tree / "src"), str(tests_dir), os.environ.get("PYTHONPATH", "")]),
            )
            cmd = [
                python, "-m", "pytest", "-p", "pytest_report", "-q", "-p", "no:cacheprovider",
                "--tb=short", "-o", "addopts=-m 'not stress'",
                *[f"--ignore={i}" for i in IGNORE], "tests",
            ]
            p = sh(cmd, cwd=tree, env=env, check=False)
            _write_lf(log_dir / "pytest.log", p.stdout + "\n" + p.stderr)
            sh([
                python, str(tests_dir / "grade.py"),
                "--results", str(results_file),
                "--f2p", str(tests_dir / "fail_to_pass.json"),
                "--p2p", str(tests_dir / "pass_to_pass.json"),
                "--out", str(log_dir),
            ])
        else:
            env = dict(os.environ, REPO_DIR=str(tree), LOG_DIR=str(log_dir),
                       PYTHONPATH=str(tree / "src"),
                       PATH=str(pathlib.Path(python).parent) + os.pathsep + os.environ["PATH"])
            if apply_solution:
                sh(["bash", str(task_dir / "solution" / "solve.sh")], env=env)
            sh(["bash", str(task_dir / "tests" / "test.sh")], env=env)
        reward = float((log_dir / "reward.txt").read_text(encoding="utf-8"))
        detail = json.loads((log_dir / "details.json").read_text(encoding="utf-8"))
        return reward, detail
    finally:
        shutil.rmtree(log_dir, ignore_errors=True)


def validate_task(task_dir, repo, python):
    task_dir = pathlib.Path(task_dir).resolve()
    commit = (task_dir / "tests" / "base_commit.txt").read_text(encoding="utf-8").strip()
    rec = {"id": task_dir.name, "base_commit": commit}
    for mode in ("nop", "oracle"):
        with Worktree(repo, commit) as wt:
            reward, detail = run_verifier(task_dir, wt, python, mode == "oracle")
        rec[mode] = {"reward": reward, **detail}
    rec["nop_ok"] = rec["nop"]["reward"] == 0.0 and rec["nop"]["p2p_broken_count"] == 0
    rec["oracle_ok"] = rec["oracle"]["reward"] == 1.0
    return rec


# ------------------------------------------------------------------ mutation testing
_SWAP = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">", "+": "-", "-": "+",
         "and": "or", "or": "and", "True": "False", "False": "True"}


def _added_lines(patch_text):
    """{relative_path: {new-file line numbers of lines the patch adds}} (context lines excluded)."""
    out, cur, n = {}, None, 0
    for ln in patch_text.splitlines():
        if ln.startswith("+++ b/"):
            cur = ln[6:]
            out[cur] = set()
            continue
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", ln)
        if m:
            n = int(m.group(1))
        elif cur and ln.startswith("+"):
            out[cur].add(n)
            n += 1
        elif cur and ln.startswith(" "):
            n += 1
    return out


def _mutants(source, lines):
    """Yield (description, mutated_source) using token-level operator mutations on `lines`."""
    src_lines = source.splitlines(keepends=True)
    toks = list(tokenize.generate_tokens(io.StringIO(source).readline))
    for i, tk in enumerate(toks):
        row, col = tk.start
        if row not in lines or tk.type not in (tokenize.OP, tokenize.NAME, tokenize.NUMBER):
            continue
        s = tk.string
        repl = None
        if s in _SWAP and not (s in "+-" and toks[i - 1].string in ("(", ",", "=", "[", "return")):
            repl = _SWAP[s]
        elif s == "not":
            repl = ""
        elif s == "is" and toks[i + 1].string != "not":
            repl = "is not"
        elif tk.type == tokenize.NUMBER and s.isdigit() and int(s) < 100:
            repl = str(int(s) + 1)
        if repl is None:
            continue
        line = src_lines[row - 1]
        new = line[:col] + repl + line[col + len(s):]
        mutated = "".join(src_lines[:row - 1] + [new] + src_lines[row:])
        try:
            compile(mutated, "<mutant>", "exec")
        except SyntaxError:
            continue
        yield f"{row}: {s!r} -> {repl!r}  | {line.strip()[:70]}", mutated


def mutation_test(task_dir, repo, python, limit=60):
    """Mutate only the lines the reference patch adds; a good test-suite kills every mutant."""
    task_dir = pathlib.Path(task_dir).resolve()
    commit = (task_dir / "tests" / "base_commit.txt").read_text(encoding="utf-8").strip()
    patch = task_dir / "solution" / "solution.patch"
    added = _added_lines(patch.read_text(encoding="utf-8"))
    feat = [f"tests/{f.name}" for f in (task_dir / "tests").glob("test_task_*.py")]
    f2p = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    p2p = json.loads((task_dir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
    # a mutant is killed by a failing feature test OR a failing guard test shipped in the task
    watch = f2p + [n for n in p2p if n.startswith("tests/test_task_")]
    with Worktree(repo, commit) as wt:
        sh(["git", "apply", str(patch)], cwd=wt)
        for f in (task_dir / "tests").glob("test_task_*.py"):
            shutil.copy(f, wt / "tests" / f.name)
        killed, survived, total = 0, [], 0
        for rel, lines in added.items():
            if not rel.endswith(".py"):
                continue
            path = wt / rel
            original = path.read_text(encoding="utf-8")
            for desc, mutated in list(_mutants(original, lines))[:limit]:
                total += 1
                _write_lf(path, mutated)
                res = run_pytest(wt, files=feat, python=python, extra=["-x"])
                _write_lf(path, original)
                if any(res.get(n) != "passed" for n in watch):
                    killed += 1
                else:
                    survived.append(f"{rel}:{desc}")
    return {"id": task_dir.name, "mutants": total, "killed": killed,
            "score": round(killed / total, 3) if total else None, "survived": survived}
