"""LLM proposer: asks a model for NEW feature tasks and writes them into the catalog.

The model only *proposes* (instruction + reference patch + tests). Acceptance is decided by the
deterministic gate in core.generate (nop fails, oracle passes, no regressions) plus mutation testing,
and failures are fed back for a bounded number of repair rounds. `stub` replays saved responses so the
pipeline can be exercised offline.
"""
import json
import os
import pathlib
import re
import urllib.error
import urllib.request

from .analyze import analyze

DEFAULT_GEMINI_MODELS = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
)

LAST_GEMINI_RUN = {}

PROMPT = """You are designing feature-development tasks to evaluate AI coding agents on {repo}
(commit {commit}). Existing public API by module:
{api}

Propose {n} DISTINCT new features that do NOT exist upstream. They must differ in behaviour/rules
(not wording), touch different modules, and be solvable in ~50-150 lines.
Return ONLY a JSON list. Each item: {{"id": kebab-case, "title": str, "difficulty": "easy|medium|hard",
"tags": [str], "instruction": markdown with numbered precise requirements (the only thing the solver sees),
"solution_patch": unified diff against the commit (src only, with exact line context and --- a/... +++ b/... headers),
"test_file_name": "test_task_<id_snake>.py",
"test_file": full pytest file; every requirement must be tested, plus edge cases}}.
Never require network access. Do not change existing behaviour. {feedback}"""


def _write_lf(path: pathlib.Path, text: str) -> None:
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def call_anthropic(prompt, model=None):
    key = os.environ["ANTHROPIC_API_KEY"]
    body = json.dumps({"model": model or os.environ.get("CTF_MODEL", "claude-sonnet-5-5"),
                       "max_tokens": 16000, "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", body, {
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["content"][0]["text"]


def _gemini_models(model=None):
    preferred = model or os.environ.get("CTF_MODEL")
    models = []
    if preferred:
        models.append(preferred)
    for m in DEFAULT_GEMINI_MODELS:
        if m not in models:
            models.append(m)
    return models


def _call_gemini_sdk(prompt, model, key):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=key)
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    text = getattr(resp, "text", None)
    if not text:
        raise RuntimeError(f"Empty response from Gemini model {model}")
    return text


def _call_gemini_rest(prompt, model, key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }).encode()
    req = urllib.request.Request(
        url,
        body,
        {"content-type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["candidates"][0]["content"]["parts"][0]["text"]


def call_gemini(prompt, model=None):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise KeyError("GEMINI_API_KEY environment variable is not set")
    errors = []
    try:
        import google.genai  # noqa: F401
        backend = "google-genai"
        caller = _call_gemini_sdk
    except ImportError:
        backend = "rest"
        caller = _call_gemini_rest

    for candidate in _gemini_models(model):
        try:
            text = caller(prompt, candidate, key)
            LAST_GEMINI_RUN.clear()
            LAST_GEMINI_RUN.update({"model": candidate, "backend": backend})
            return text
        except urllib.error.HTTPError as exc:
            errors.append(f"{candidate}: HTTP {exc.code}")
        except Exception as exc:
            msg = str(exc).replace(key, "[REDACTED]")
            errors.append(f"{candidate}: {type(exc).__name__}: {msg[:200]}")
    raise RuntimeError("All Gemini models failed: " + "; ".join(errors))


def parse(text):
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*\n(.*?)```", text, flags=re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("["), text.rfind("]")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


def write_catalog(items, catalog):
    ids = []
    for it in items:
        d = pathlib.Path(catalog) / it["id"]
        d.mkdir(parents=True, exist_ok=True)
        _write_lf(d / "instruction.md", it["instruction"].rstrip() + "\n")
        patch = it["solution_patch"].replace("\r\n", "\n")
        if patch and not patch.endswith("\n"):
            patch += "\n"
        _write_lf(d / "solution.patch", patch)
        _write_lf(d / it["test_file_name"], it["test_file"].rstrip() + "\n")
        _write_lf(d / "spec.json", json.dumps(
            {k: it[k] for k in ("id", "title", "difficulty", "tags") if k in it},
            indent=1,
        ) + "\n")
        ids.append(it["id"])
    return ids


def propose(repo, commit, catalog, provider="anthropic", n=5, feedback="", replay=None):
    if provider == "stub":
        text = pathlib.Path(replay).read_text(encoding="utf-8")
    else:
        api = json.dumps(analyze(repo)["modules"])[:6000]
        prompt = PROMPT.format(repo="pallets/click", commit=commit, api=api, n=n, feedback=feedback)
        text = {"anthropic": call_anthropic, "gemini": call_gemini}[provider](prompt)
    return write_catalog(parse(text), catalog)
