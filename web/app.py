"""Evaluation Workbench: runs the REAL factory gate (git worktree + pytest + tests/grade.py) on demand."""
import asyncio, collections, io, json, os, pathlib, sys, tempfile, threading, time, tomllib, zipfile

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from factory import core, self_repair
from factory.analyze import analyze

# Keys are removed from the process env so untrusted patches run by pytest can never read them.
LLM_KEYS = {k: os.environ.pop(k) for k in ("GEMINI_API_KEY", "GROQ_API_KEY") if k in os.environ}

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = pathlib.Path(os.environ.get("CLICK_REPO", ROOT / "click"))
BASE = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
CI = ["https://github.com/ajx1tech/click-task-factory/actions/runs/47684073377",
      "https://github.com/ajx1tech/click-task-factory/actions/runs/47693896025",
      "https://github.com/ajx1tech/click-task-factory/actions"]
SEM = asyncio.Semaphore(1)
RATE_LOCK = threading.Lock()
SERVER_GEN_TIMESTAMPS: collections.deque[float] = collections.deque()
MAX_SERVER_GEN_PER_HOUR = 6
app = FastAPI(title="Click Task Factory Workbench")


def task_dir(tid):
    d = ROOT / "tasks" / tid
    if not (d / "task.toml").exists():
        raise HTTPException(404, "unknown task")
    return d


def evidence():
    p = ROOT / "evidence" / "validation_report.json"
    return json.loads(p.read_text()) if p.exists() else {}


async def guarded(fn, timeout=240):
    async with SEM:
        try:
            return await asyncio.wait_for(asyncio.to_thread(fn), timeout)
        except asyncio.TimeoutError:
            raise HTTPException(504, "run exceeded the time limit")


@app.get("/api/health")
def health():
    return {"repo": "pallets/click", "tag": "8.5.1", "base_commit": BASE, "ci_runs": CI,
            "repo_present": (REPO / ".git").exists(), "llm_keys_configured": bool(LLM_KEYS),
            "tasks": len(list((ROOT / "tasks").glob("*/task.toml")))}


@app.get("/api/tasks")
def tasks():
    ev, out = evidence(), []
    mut = {m["id"]: m for m in ev.get("mutation", [])}
    for d in sorted((ROOT / "tasks").glob("*/task.toml")):
        d = d.parent
        meta = tomllib.loads((d / "task.toml").read_text()).get("metadata", {})
        m = mut.get(d.name)
        out.append({"id": d.name, "difficulty": meta.get("difficulty"), "tags": meta.get("tags", []),
                    "f2p": len(json.loads((d / "tests/fail_to_pass.json").read_text())),
                    "p2p": len(json.loads((d / "tests/pass_to_pass.json").read_text())),
                    "mutation": f"{m['killed']}/{m['mutants']}" if m else None})
    return out


@app.get("/api/tasks/{tid}/files")
def files(tid: str):
    d, out = task_dir(tid), {}
    names = ["instruction.md", "task.toml", "environment/Dockerfile", "solution/solution.patch",
             "tests/fail_to_pass.json", *[str(p.relative_to(d)) for p in (d / "tests").glob("test_task_*.py")]]
    for n in names:
        out[n] = (d / n).read_text()
    p2p = json.loads((d / "tests/pass_to_pass.json").read_text())
    out["tests/pass_to_pass.json (summary)"] = f"{len(p2p)} tests, first 15:\n" + "\n".join(p2p[:15])
    return out


@app.get("/api/tasks/{tid}/download")
def download(tid: str):
    d, buf = task_dir(tid), io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in d.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f, f"{tid}/{f.relative_to(d)}")
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/zip",
                             headers={"Content-Disposition": f'attachment; filename="{tid}.zip"'})


def verify(tid, apply_solution, patch_text=None):
    d = task_dir(tid)
    with core.Worktree(REPO, BASE) as wt:
        log = ""
        if patch_text:
            pf = pathlib.Path(tempfile.mkdtemp()) / "cand.patch"
            pf.write_text(patch_text)
            r = core.sh(["git", "apply", str(pf)], cwd=wt, check=False)
            log = (r.stdout + r.stderr).strip()
            if r.returncode != 0:
                return {"applied": False, "reward": 0.0, "log": log or "git apply failed"}
        reward, detail = core.run_verifier(d, wt, sys.executable, apply_solution)
        return {"applied": True, "reward": reward, "log": log, **detail}


@app.post("/api/tasks/{tid}/run")
async def run(tid: str, mode: str = "nop"):
    d = task_dir(tid)
    if mode == "nop":
        return await guarded(lambda: verify(tid, False))
    if mode == "oracle":
        return await guarded(lambda: verify(tid, True))
    if mode == "mutate":
        return await guarded(lambda: core.mutation_test(d, REPO, sys.executable), 240)
    raise HTTPException(400, "mode must be nop|oracle|mutate")


class Candidate(BaseModel):
    task_id: str
    patch_text: str


@app.post("/api/sandbox/evaluate")
async def evaluate(c: Candidate):
    task_dir(c.task_id)
    if len(c.patch_text) > 100_000:
        raise HTTPException(413, "patch too large")
    paths = [l[6:] for l in c.patch_text.splitlines() if l.startswith("+++ b/")]
    if any(not p.startswith("src/") or ".." in p for p in paths):
        raise HTTPException(400, "patch may only modify files under src/")
    return await guarded(lambda: verify(c.task_id, False, c.patch_text.replace("\r\n", "\n") if c.patch_text.strip() else None))


@app.get("/api/sandbox/presets/{tid}")
async def presets(tid: str):
    d = task_dir(tid)
    oracle = (d / "solution/solution.patch").read_text()

    def mutant():
        added = core._added_lines(oracle)
        with core.Worktree(REPO, BASE) as wt:
            pf = pathlib.Path(tempfile.mkdtemp()) / "o.patch"
            pf.write_text(oracle)
            core.sh(["git", "apply", str(pf)], cwd=wt)
            for rel, lines in added.items():
                if not rel.endswith(".py"):
                    continue
                orig = (wt / rel).read_text()
                for desc, mutated in core._mutants(orig, lines):
                    (wt / rel).write_text(mutated)
                    return {"description": desc, "patch": core.sh(["git", "diff"], cwd=wt).stdout}
    m = await guarded(mutant)
    return {"nop": {"label": "Empty patch (expect 0.0)", "patch": ""},
            "buggy": {"label": "Reference patch with one injected bug: " + m["description"], "patch": m["patch"]},
            "oracle": {"label": "Reference patch (expect 1.0)", "patch": oracle}}


@app.get("/api/evidence")
def ev():
    return evidence()


@app.get("/api/analyzer")
def analyzer():
    data = analyze(REPO)
    proof_path = ROOT / "evidence" / "live_llm_proposer_proof.md"
    proof_md = proof_path.read_text(encoding="utf-8") if proof_path.exists() else ""
    return {
        **data,
        "n_modules": len(data["modules"]),
        "n_test_files": len(data["test_files"]),
        "proof_md": proof_md,
    }


class LiveGenerateRequest(BaseModel):
    module_name: str = "utils.py"
    feature_hint: str = ""
    provider: str = "auto"
    custom_api_key: str = ""


def _resolve_request_keys(provider: str, custom_api_key: str) -> tuple[dict[str, str], bool]:
    key = (custom_api_key or "").strip()
    if key:
        if provider == "gemini":
            return {"GEMINI_API_KEY": key}, True
        if provider == "groq":
            return {"GROQ_API_KEY": key}, True
        if key.startswith("gsk_"):
            return {"GROQ_API_KEY": key}, True
        if key.startswith("AIza"):
            return {"GEMINI_API_KEY": key}, True
        return {"GEMINI_API_KEY": key, "GROQ_API_KEY": key}, True
    return dict(LLM_KEYS), False


@app.post("/api/generate/live")
async def generate_live(req: LiveGenerateRequest):
    if req.module_name not in self_repair.ALLOWED_MODULES:
        raise HTTPException(400, f"module_name must be one of: {', '.join(self_repair.ALLOWED_MODULES)}")
    if req.provider not in ("auto", "gemini", "groq"):
        raise HTTPException(400, "provider must be auto|gemini|groq")

    req_keys, using_custom = _resolve_request_keys(req.provider, req.custom_api_key)
    has_gemini = bool(req_keys.get("GEMINI_API_KEY"))
    has_groq = bool(req_keys.get("GROQ_API_KEY"))
    if (req.provider == "gemini" and not has_gemini) or (req.provider == "groq" and not has_groq) or (req.provider == "auto" and not (has_gemini or has_groq)):
        raise HTTPException(400, "No LLM API key configured for this provider. Supply a custom Gemini or Groq key.")

    if not using_custom:
        now = time.monotonic()
        with RATE_LOCK:
            while SERVER_GEN_TIMESTAMPS and now - SERVER_GEN_TIMESTAMPS[0] > 3600:
                SERVER_GEN_TIMESTAMPS.popleft()
            if len(SERVER_GEN_TIMESTAMPS) >= MAX_SERVER_GEN_PER_HOUR:
                raise HTTPException(
                    429,
                    f"Server-key rate limit reached (max {MAX_SERVER_GEN_PER_HOUR} live generations/hour). Paste your own Gemini or Groq API key to run immediately.",
                )
            SERVER_GEN_TIMESTAMPS.append(now)

    return await guarded(
        lambda: self_repair.generate_task_with_repair(
            REPO,
            req.module_name,
            req.feature_hint,
            req_keys,
            provider=req.provider,
            max_repairs=3,
        ),
        timeout=180,
    )


@app.get("/api/generate/download/{download_id}")
def download_generated(download_id: str):
    item = self_repair.get_cached_zip(download_id)
    if item is None:
        raise HTTPException(404, "generated Harbor package not found or expired")
    filename, zip_bytes = item
    return StreamingResponse(
        io.BytesIO(zip_bytes),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/")
def index():
    return FileResponse(ROOT / "web/static/index.html")
