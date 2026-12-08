"""Closed-loop Self-Repairing Live Task Generator for Click Task Factory.

Generates novel Click feature tasks grounded in real Click source code using
search-and-replace JSON edits, verifies them in an isolated git worktree against
a fast deterministic gate (py_compile, git diff, nop fail, oracle pass, Click
module regression pass), runs up to `max_repairs` LLM repair rounds on exact
error/traceback feedback, and exports a Harbor v0.25.0 zip in an LRU cache.
"""
from __future__ import annotations

import collections
import io
import json
import os
import pathlib
import py_compile
import re
import secrets
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile

from . import core
from .analyze import analyze

BASE = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
TAG = "8.5.1"

ALLOWED_MODULES = (
    "types.py",
    "utils.py",
    "formatting.py",
    "core.py",
    "decorators.py",
)

MODULE_REGRESSION_TESTS = {
    "types.py": ["tests/test_types"],
    "utils.py": ["tests/test_utils"],
    "formatting.py": ["tests/test_formatting.py"],
    "core.py": ["tests/test_commands.py"],
    "decorators.py": ["tests/test_command_decorators.py"],
}

GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
)
GROQ_MODELS = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
)
_GROQ_DISCOVERED: list[str] | None = None


def _get_groq_models(api_key: str) -> list[str]:
    global _GROQ_DISCOVERED
    if _GROQ_DISCOVERED is not None:
        return _GROQ_DISCOVERED
    try:
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_key}", "User-Agent": "click-task-factory/0.1"},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.load(resp)
        skip = ("whisper", "guard", "orpheus", "tts", "embed")
        live_ids = [
            m["id"]
            for m in (data.get("data") or [])
            if isinstance(m, dict) and m.get("id") and not any(s in m["id"].lower() for s in skip)
        ]
        ordered = [m for m in GROQ_MODELS if m in live_ids]
        for m in live_ids:
            if m not in ordered:
                ordered.append(m)
        if ordered:
            _GROQ_DISCOVERED = ordered[:5]
            return _GROQ_DISCOVERED
    except Exception:
        pass
    return list(GROQ_MODELS)

MAX_CACHED_ZIPS = 10
_ZIP_LOCK = threading.Lock()
_ZIP_CACHE: collections.OrderedDict[str, tuple[str, bytes]] = collections.OrderedDict()


def _write_lf(path: pathlib.Path, text: str) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def _redact(text: str, secrets_list: list[str]) -> str:
    out = str(text)
    for s in secrets_list:
        if s:
            out = out.replace(s, "[REDACTED]")
    return out


def _cache_zip(task_id: str, zip_bytes: bytes) -> str:
    download_id = secrets.token_urlsafe(8)
    filename = f"{task_id}.zip"
    with _ZIP_LOCK:
        while len(_ZIP_CACHE) >= MAX_CACHED_ZIPS:
            _ZIP_CACHE.popitem(last=False)
        _ZIP_CACHE[download_id] = (filename, zip_bytes)
    return download_id


def get_cached_zip(download_id: str) -> tuple[str, bytes] | None:
    with _ZIP_LOCK:
        item = _ZIP_CACHE.get(download_id)
        if item is not None:
            _ZIP_CACHE.move_to_end(download_id)
        return item


def _excerpt_source(text: str, max_chars: int = 24000) -> str:
    text = text.replace("\r\n", "\n")
    if len(text) <= max_chars:
        return text
    head_budget = int(max_chars * 0.35)
    tail_budget = max_chars - head_budget
    head_cut = text.rfind("\n", 0, head_budget)
    if head_cut <= 0:
        head_cut = head_budget
    tail_cut = text.find("\n", len(text) - tail_budget)
    if tail_cut <= head_cut:
        tail_cut = len(text) - tail_budget
    return (
        text[:head_cut]
        + "\n\n# ... [middle of file omitted; copy exact verbatim lines from shown sections] ...\n\n"
        + text[tail_cut + 1 :]
    )


def _read_base_file(repo_path: pathlib.Path, rel_path: str, base_commit: str) -> str:
    res = core.sh(["git", "show", f"{base_commit}:{rel_path}"], cwd=repo_path, check=False)
    if res.returncode == 0:
        return res.stdout.replace("\r\n", "\n")
    return (repo_path / rel_path).read_text(encoding="utf-8").replace("\r\n", "\n")


def _extract_keys(llm_keys: dict[str, str] | None) -> tuple[str | None, str | None]:
    keys = llm_keys or {}
    gemini = keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY") or keys.get("gemini")
    groq = keys.get("GROQ_API_KEY") or keys.get("groq")
    return (gemini.strip() if gemini else None), (groq.strip() if groq else None)


def _call_gemini_rest(prompt: str, model: str, api_key: str, timeout: int = 45) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini {model} returned no candidates")
    parts = candidates[0].get("content", {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    if not text.strip():
        raise RuntimeError(f"Gemini {model} returned empty text")
    return text


def _call_groq_rest(prompt: str, model: str, api_key: str, timeout: int = 45) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "click-task-factory/0.1",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError(f"Groq {model} returned no choices")
    text = choices[0].get("message", {}).get("content", "")
    if not text.strip():
        raise RuntimeError(f"Groq {model} returned empty content")
    return text


def _call_llm(
    prompt: str,
    llm_keys: dict[str, str] | None,
    provider: str = "auto",
) -> tuple[str, str, str]:
    """Call Gemini (with fallback chain) and/or Groq REST APIs. Returns (text, provider, model)."""
    gemini_key, groq_key = _extract_keys(llm_keys)
    secrets_list = [s for s in (gemini_key, groq_key) if s]

    attempts: list[tuple[str, str, str]] = []
    if provider in ("auto", "gemini") and gemini_key:
        for m in GEMINI_MODELS:
            attempts.append(("gemini", m, gemini_key))
    if provider in ("auto", "groq") and groq_key:
        for gm in _get_groq_models(groq_key):
            attempts.append(("groq", gm, groq_key))

    if not attempts:
        raise ValueError(
            f"No API key configured for provider={provider!r}. "
            "Configure GEMINI_API_KEY / GROQ_API_KEY or supply a custom key."
        )

    errors: list[str] = []
    for prov, model, key in attempts:
        for attempt_try in range(2):
            try:
                if prov == "gemini":
                    return _call_gemini_rest(prompt, model, key), prov, model
                return _call_groq_rest(prompt, model, key), prov, model
            except urllib.error.HTTPError as exc:
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", errors="replace")[:200]
                except Exception:
                    pass
                if exc.code in (429, 503) and attempt_try == 0:
                    time.sleep(1.5)
                    continue
                errors.append(f"{prov}/{model}: HTTP {exc.code} {_redact(detail, secrets_list)}")
                break
            except Exception as exc:
                errors.append(f"{prov}/{model}: {type(exc).__name__}: {_redact(str(exc), secrets_list)[:200]}")
                break

    raise RuntimeError("All LLM providers failed: " + "; ".join(errors))


def _parse_json_object(text: str) -> dict:
    raw = text.strip()
    fence = re.search(r"```(?:json)?\s*\n(.*?)```", raw, flags=re.DOTALL)
    if fence:
        raw = fence.group(1).strip()
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end > start:
            obj = json.loads(raw[start : end + 1])
        else:
            raise
    if not isinstance(obj, dict):
        raise ValueError("LLM response must be a JSON object, not a list or primitive")
    return obj


def _validate_proposal(obj: dict, wt: pathlib.Path) -> tuple[dict, list[str]]:
    """Validate proposal schema, path allowlists, and test filename rules."""
    required = ("task_id", "title", "instruction_md", "edits", "test_filename", "test_code")
    missing = [k for k in required if k not in obj or not obj[k]]
    if missing:
        raise ValueError(f"Missing or empty required JSON fields: {', '.join(missing)}")

    task_id = re.sub(r"[^a-z0-9-]+", "-", str(obj["task_id"]).strip().lower()).strip("-")
    if not task_id or len(task_id) < 3:
        raise ValueError("task_id must be a non-empty kebab-case slug (at least 3 chars)")

    test_filename = str(obj["test_filename"]).strip()
    if not re.fullmatch(r"test_task_[a-z0-9_]+\.py", test_filename):
        raise ValueError(
            f"test_filename {test_filename!r} must match 'test_task_<snake_case>.py'"
        )

    edits = obj["edits"]
    if not isinstance(edits, list) or not edits:
        raise ValueError("'edits' must be a non-empty list of {file, search, replace} objects")

    norm_edits = []
    for idx, ed in enumerate(edits):
        if not isinstance(ed, dict):
            raise ValueError(f"edits[{idx}] must be an object")
        rel = str(ed.get("file", "")).strip().replace("\\", "/")
        search = ed.get("search")
        replace = ed.get("replace")
        if not re.fullmatch(r"src/click/[A-Za-z0-9_]+\.py", rel) or ".." in rel:
            raise ValueError(
                f"edits[{idx}].file {rel!r} must target a top-level file matching src/click/*.py"
            )
        if not (wt / rel).is_file():
            raise ValueError(f"edits[{idx}].file {rel!r} does not exist in base commit")
        if not isinstance(search, str) or not search:
            raise ValueError(f"edits[{idx}].search must be a non-empty string")
        if not isinstance(replace, str):
            raise ValueError(f"edits[{idx}].replace must be a string")
        norm_edits.append({"file": rel, "search": search.replace("\r\n", "\n"), "replace": replace.replace("\r\n", "\n")})

    difficulty = str(obj.get("difficulty", "medium")).strip().lower()
    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"
    tags = obj.get("tags")
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        tags = []

    clean = {
        "task_id": task_id,
        "title": str(obj["title"]).strip(),
        "difficulty": difficulty,
        "tags": [t.strip() for t in tags if t.strip()][:6],
        "instruction_md": str(obj["instruction_md"]).replace("\r\n", "\n").strip() + "\n",
        "edits": norm_edits,
        "test_filename": test_filename,
        "test_code": str(obj["test_code"]).replace("\r\n", "\n").rstrip() + "\n",
    }
    return clean, []


def _run_pytest_with_log(
    tree: pathlib.Path,
    files: list[str],
    python: str,
    ignore: tuple[str, ...] | list[str] = (),
) -> tuple[dict[str, str], str]:
    out = tree / ".ctf_results.json"
    out.unlink(missing_ok=True)
    env = dict(
        os.environ,
        CTF_RESULTS=str(out),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONPATH=os.pathsep.join([str(tree / "src"), str(core.PLUGIN_DIR), os.environ.get("PYTHONPATH", "")]),
    )
    cmd = [
        python,
        "-m",
        "pytest",
        "-p",
        "pytest_report",
        "-q",
        "-p",
        "no:cacheprovider",
        "--tb=short",
        "-o",
        "addopts=-m 'not stress'",
        *[f"--ignore={i}" for i in ignore],
        *files,
    ]
    proc = core.sh(cmd, cwd=tree, env=env, check=False)
    res = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    click_file = res.pop("__click_file__", "")
    if click_file and click_file != "IMPORT_FAILED":
        if not pathlib.Path(click_file).resolve().is_relative_to(tree.resolve()):
            raise RuntimeError(f"tests imported click from {click_file}, not from {tree}/src")
    output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    return res, output


def _build_initial_prompt(
    module_name: str,
    feature_hint: str,
    api_summary: dict,
    module_source: str,
    init_source: str,
) -> str:
    hint_block = (
        f"Requested feature idea: {feature_hint.strip()}"
        if feature_hint and feature_hint.strip()
        else f"Feature goal: Invent ONE novel, practical feature in `src/click/{module_name}` that does NOT exist in Click {TAG}."
    )
    symbols_json = json.dumps(api_summary["modules"], indent=1)
    return f"""You are a senior Python engineer designing a self-contained Harbor feature-development benchmark task on `pallets/click` @ `{TAG}` (`{BASE}`).

{hint_block}

Primary target module: `src/click/{module_name}` (you may also update `src/click/__init__.py` if exporting a new public symbol).

Existing public symbols across all Click modules (do NOT duplicate or break any existing symbol):
{symbols_json}

Exact source of `src/click/{module_name}`:
```python
{module_source}
```

Exact source of `src/click/__init__.py`:
```python
{init_source}
```

Return ONLY a single strict JSON object with these exact keys:
{{
  "task_id": "kebab-case-id",
  "title": "Short descriptive title",
  "difficulty": "easy|medium|hard",
  "tags": ["tag1", "tag2"],
  "instruction_md": "Detailed markdown requirements specification (only thing a solver sees)",
  "edits": [
    {{
      "file": "src/click/{module_name}",
      "search": "EXACT verbatim contiguous block from the file above (with enough lines to be unique)",
      "replace": "Replacement block implementing the feature"
    }}
  ],
  "test_filename": "test_task_<snake_case>.py",
  "test_code": "Complete pytest file testing all requirements and edge cases"
}}

Critical rules for passing the automated verification gate:
1. `edits`: Every `file` MUST match `src/click/*.py`. Every `search` MUST appear verbatim and uniquely in the shown file (preserve exact indentation and blank lines). Do NOT emit unified diff `+/-` markers.
2. `test_filename`: MUST match `test_task_*.py`.
3. `test_code`: At module top-level, write `import click` (or `import click.{module_name[:-3]}`) instead of `from click import <new_symbol>`. Access any newly added symbol INSIDE test functions (e.g. `click.new_helper(...)`), so pytest can collect all test functions on the unmodified base commit (`nop`) and fail cleanly rather than failing collection with `ImportError`.
4. If adding a public helper/type on `click` (e.g., `click.echo_table`), include a second edit in `edits` exporting it in `src/click/__init__.py`.
5. Do NOT require trailing spaces at the end of lines unless explicitly specified in `instruction_md`.
6. Never require network access or external non-stdlib dependencies, and do not break any existing Click tests.
"""


def _build_repair_prompt(
    initial_prompt: str,
    previous_proposal: dict | str,
    stage: str,
    error_detail: str,
) -> str:
    prev_str = (
        json.dumps(previous_proposal, indent=1)
        if isinstance(previous_proposal, dict)
        else str(previous_proposal)
    )
    if len(prev_str) > 12000:
        prev_str = prev_str[:12000] + "\n... [truncated]"
    return f"""{initial_prompt}

---
PREVIOUS ATTEMPT FAILED AT STAGE `{stage}`.
Exact error / pytest traceback from the verification gate:
```
{error_detail[:5000]}
```

Previous JSON output:
```json
{prev_str}
```

Fix the exact problem reported above and return the corrected complete JSON object only.
Make sure `edits[*].search` matches verbatim unique text in the base source files, Python syntax is valid, tests FAIL on the unmodified base commit (`nop`), ALL feature tests PASS with your edits (`oracle`), and existing Click regression tests pass with 0 failures.
"""


def _evaluate_candidate(
    proposal: dict,
    repo_path: pathlib.Path,
    module_name: str,
    base_commit: str,
) -> tuple[bool, str, str, dict]:
    """Run Worktree synthesis + fast gate.

    Returns (ok, stage, detail_or_error, artifacts_dict).
    """
    with core.Worktree(repo_path, base_commit) as wt:
        # 1. Validate schema & paths against real base worktree
        try:
            clean, _ = _validate_proposal(proposal, wt)
        except Exception as exc:
            return False, "validate", str(exc), {}

        # 2. Apply exact search -> replace edits
        edited_files: list[str] = []
        for idx, ed in enumerate(clean["edits"]):
            target = wt / ed["file"]
            content = target.read_text(encoding="utf-8").replace("\r\n", "\n")
            count = content.count(ed["search"])
            if count == 0:
                snippet = ed["search"][:160].replace("\n", "\\n")
                return (
                    False,
                    "apply",
                    f"edits[{idx}] search string not found verbatim in {ed['file']}: {snippet!r}",
                    clean,
                )
            if count > 1:
                return (
                    False,
                    "apply",
                    f"edits[{idx}] search string matched {count} locations in {ed['file']}; include more surrounding context so it matches uniquely.",
                    clean,
                )
            _write_lf(target, content.replace(ed["search"], ed["replace"], 1))
            if ed["file"] not in edited_files:
                edited_files.append(ed["file"])

        # 3. Write test file & py_compile edited files + test file
        test_rel = f"tests/{clean['test_filename']}"
        test_path = wt / test_rel
        _write_lf(test_path, clean["test_code"])

        for rel in edited_files:
            try:
                py_compile.compile(str(wt / rel), doraise=True)
            except py_compile.PyCompileError as exc:
                return False, "py_compile", f"Syntax error in {rel}: {exc.msg}", clean

        try:
            py_compile.compile(str(test_path), doraise=True)
        except py_compile.PyCompileError as exc:
            return False, "py_compile", f"Syntax error in {test_rel}: {exc.msg}", clean

        # 4. Synthesize guaranteed-valid unified diff via git diff
        diff_res = core.sh(["git", "diff", "--", "src"], cwd=wt, check=False)
        patch_text = diff_res.stdout.replace("\r\n", "\n")
        if not patch_text.strip():
            return False, "apply", "Edits produced an empty git diff (replace identical to search).", clean
        if not patch_text.endswith("\n"):
            patch_text += "\n"

        # 5a. Gate (a): feature tests MUST fail on unmodified base commit (nop)
        core.sh(["git", "checkout", "--", "src"], cwd=wt)
        nop_res, nop_out = _run_pytest_with_log(wt, [test_rel], sys.executable)
        if not nop_res:
            return (
                False,
                "nop_gate",
                f"0 tests collected on unmodified base commit ({test_rel}). Avoid top-level imports of new symbols so pytest collects all tests cleanly.\n{nop_out[-2500:]}",
                clean,
            )
        if all(o == "passed" for o in nop_res.values()):
            return (
                False,
                "nop_gate",
                f"All {len(nop_res)} feature tests already PASSED on unmodified base commit (`nop`). Tests must detect the missing feature and fail before the patch is applied.",
                clean,
            )

        # 5b. Gate (b): apply synthesized patch and verify ALL feature tests PASS (oracle)
        patch_file = wt / ".ctf_candidate.patch"
        _write_lf(patch_file, patch_text)
        apply_res = core.sh(["git", "apply", str(patch_file)], cwd=wt, check=False)
        patch_file.unlink(missing_ok=True)
        if apply_res.returncode != 0:
            return (
                False,
                "apply",
                f"Synthesized git diff failed to re-apply cleanly:\n{apply_res.stdout}\n{apply_res.stderr}",
                clean,
            )

        oracle_res, oracle_out = _run_pytest_with_log(wt, [test_rel], sys.executable)
        if not oracle_res:
            return (
                False,
                "oracle_gate",
                f"0 tests collected with patch applied ({test_rel}):\n{oracle_out[-2500:]}",
                clean,
            )
        bad_oracle = {n: o for n, o in oracle_res.items() if o != "passed"}
        if bad_oracle:
            return (
                False,
                "oracle_gate",
                f"{len(bad_oracle)}/{len(oracle_res)} feature tests failed/errored with edits applied:\n{oracle_out[-3500:]}",
                clean,
            )

        f2p = sorted(n for n in oracle_res if oracle_res[n] == "passed" and nop_res.get(n) != "passed")
        guard = sorted(n for n in oracle_res if oracle_res[n] == "passed" and nop_res.get(n) == "passed")
        if not f2p:
            return (
                False,
                "nop_gate",
                "No fail-to-pass tests found: feature tests must fail on base commit and pass with patch.",
                clean,
            )

        # 5c. Gate (c): corresponding Click regression test file passes with 0 failures
        reg_files = MODULE_REGRESSION_TESTS.get(module_name, ["tests/test_basic.py"])
        reg_res, reg_out = _run_pytest_with_log(wt, reg_files, sys.executable, ignore=core.IGNORE)
        bad_reg = [n for n, o in reg_res.items() if o in ("failed", "error")]
        if not reg_res or bad_reg:
            return (
                False,
                "regression_gate",
                f"Regression tests failed in {', '.join(reg_files)} ({len(bad_reg)} failures):\n{reg_out[-3500:]}",
                clean,
            )

        p2p = sorted([n for n, o in reg_res.items() if o == "passed"] + guard)
        artifacts = {
            **clean,
            "solution_patch": patch_text,
            "f2p": f2p,
            "p2p": p2p,
            "regression_files": reg_files,
        }
        return True, "verified", f"Passed: f2p={len(f2p)}, p2p={len(p2p)} (0 regressions)", artifacts


def _build_harbor_zip(artifacts: dict, base_commit: str, tag: str) -> bytes:
    """Assemble a complete Harbor v0.25.0 task package in a temp directory and zip it."""
    tid = artifacts["task_id"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        cat_dir = tmp_path / "catalog"
        cat_task = cat_dir / tid
        cat_task.mkdir(parents=True)
        _write_lf(cat_task / "instruction.md", artifacts["instruction_md"])
        _write_lf(cat_task / "solution.patch", artifacts["solution_patch"])
        _write_lf(cat_task / artifacts["test_filename"], artifacts["test_code"])

        out_dir = tmp_path / "tasks"
        meta = {
            "repo": "pallets/click",
            "url": "https://github.com/pallets/click",
            "license": "BSD-3-Clause",
            "author": "click-task-factory",
        }
        spec = {
            "id": tid,
            "difficulty": artifacts.get("difficulty", "medium"),
            "tags": artifacts.get("tags", []),
        }
        pkg_dir = core.write_package(
            out_dir,
            spec,
            cat_dir,
            base_commit,
            tag,
            artifacts["f2p"],
            artifacts["p2p"],
            meta,
        )

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(pkg_dir.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts:
                    zf.write(f, f"{tid}/{f.relative_to(pkg_dir).as_posix()}")
        return buf.getvalue()


def generate_task_with_repair(
    repo_path: str | pathlib.Path,
    module_name: str,
    feature_hint: str,
    llm_keys: dict[str, str] | None,
    provider: str = "auto",
    max_repairs: int = 3,
) -> dict:
    """Closed-loop live task generator with bounded self-repair and Harbor .zip export."""
    t_total = time.monotonic()
    if module_name not in ALLOWED_MODULES:
        raise ValueError(f"Unsupported module {module_name!r}; allowed: {', '.join(ALLOWED_MODULES)}")
    if provider not in ("auto", "gemini", "groq"):
        raise ValueError(f"Unsupported provider {provider!r}; expected auto|gemini|groq")

    repo = pathlib.Path(repo_path).resolve()
    gemini_key, groq_key = _extract_keys(llm_keys)
    secrets_list = [s for s in (gemini_key, groq_key) if s]

    # Step 1: Ground in real source + factory.analyze symbols
    api_summary = analyze(repo)
    module_source = _excerpt_source(_read_base_file(repo, f"src/click/{module_name}", BASE))
    init_source = _excerpt_source(_read_base_file(repo, "src/click/__init__.py", BASE), max_chars=8000)

    initial_prompt = _build_initial_prompt(
        module_name=module_name,
        feature_hint=feature_hint,
        api_summary=api_summary,
        module_source=module_source,
        init_source=init_source,
    )

    trace: list[dict] = []
    prompt = initial_prompt
    last_error = ""
    last_provider = ""
    last_model = ""

    for round_idx in range(1, max_repairs + 2):
        phase = "generate" if round_idx == 1 else "repair"
        t_round = time.monotonic()

        # Step 2: Call LLM
        try:
            raw_text, used_provider, used_model = _call_llm(prompt, llm_keys, provider=provider)
            last_provider, last_model = used_provider, used_model
        except ValueError:
            raise
        except Exception as exc:
            err = _redact(str(exc), secrets_list)
            trace.append(
                {
                    "round": round_idx,
                    "phase": phase,
                    "status": "failed",
                    "stage": "llm",
                    "provider": last_provider or provider,
                    "model": last_model or "-",
                    "elapsed_sec": round(time.monotonic() - t_round, 2),
                    "summary": "LLM request failed",
                    "error": err,
                }
            )
            last_error = err
            break

        # Parse JSON
        try:
            proposal = _parse_json_object(raw_text)
        except Exception as exc:
            err = f"Invalid JSON from model: {exc}"
            trace.append(
                {
                    "round": round_idx,
                    "phase": phase,
                    "status": "failed",
                    "stage": "parse",
                    "provider": used_provider,
                    "model": used_model,
                    "elapsed_sec": round(time.monotonic() - t_round, 2),
                    "summary": "JSON parse failed",
                    "error": err,
                }
            )
            last_error = err
            if round_idx <= max_repairs:
                prompt = _build_repair_prompt(initial_prompt, raw_text[:4000], "parse", err)
            continue

        # Step 3: Worktree synthesis + fast gate
        ok, stage, detail, artifacts = _evaluate_candidate(proposal, repo, module_name, BASE)
        elapsed_round = round(time.monotonic() - t_round, 2)

        if ok:
            # Step 5: Harbor package export + LRU zip cache
            zip_bytes = _build_harbor_zip(artifacts, BASE, TAG)
            download_id = _cache_zip(artifacts["task_id"], zip_bytes)
            trace.append(
                {
                    "round": round_idx,
                    "phase": phase,
                    "status": "passed",
                    "stage": "verified",
                    "provider": used_provider,
                    "model": used_model,
                    "elapsed_sec": elapsed_round,
                    "summary": detail,
                    "error": None,
                }
            )
            return {
                "ok": True,
                "task_id": artifacts["task_id"],
                "title": artifacts["title"],
                "difficulty": artifacts["difficulty"],
                "tags": artifacts["tags"],
                "module_name": module_name,
                "provider_used": used_provider,
                "model_used": used_model,
                "instruction_md": artifacts["instruction_md"],
                "solution_patch": artifacts["solution_patch"],
                "test_filename": artifacts["test_filename"],
                "test_code": artifacts["test_code"],
                "f2p": artifacts["f2p"],
                "f2p_count": len(artifacts["f2p"]),
                "p2p_count": len(artifacts["p2p"]),
                "regression_files": artifacts["regression_files"],
                "download_id": download_id,
                "rounds": len(trace),
                "elapsed_sec": round(time.monotonic() - t_total, 2),
                "trace": trace,
                "error": None,
            }

        # Step 4: Record failure & prepare bounded self-repair prompt
        trace.append(
            {
                "round": round_idx,
                "phase": phase,
                "status": "failed",
                "stage": stage,
                "provider": used_provider,
                "model": used_model,
                "elapsed_sec": elapsed_round,
                "summary": f"Gate rejected at {stage}",
                "error": detail,
            }
        )
        last_error = detail
        if round_idx <= max_repairs:
            prompt = _build_repair_prompt(initial_prompt, proposal, stage, detail)

    return {
        "ok": False,
        "task_id": None,
        "title": None,
        "module_name": module_name,
        "provider_used": last_provider or None,
        "model_used": last_model or None,
        "f2p": [],
        "f2p_count": 0,
        "p2p_count": 0,
        "download_id": None,
        "rounds": len(trace),
        "elapsed_sec": round(time.monotonic() - t_total, 2),
        "trace": trace,
        "error": last_error or "Task generation failed",
    }
