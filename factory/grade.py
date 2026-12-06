"""Reward computation, identical to the hackathon rules.

reward = 0.0 if any pass_to_pass (regression) test is not passing,
         else (#passing fail_to_pass) / (#fail_to_pass)  ->  1.0 when all pass.
"""
import argparse
import json
import pathlib


def compute_reward(results, f2p, p2p):
    ok = lambda n: results.get(n) == "passed"
    broken = [n for n in p2p if not ok(n)]
    passed = [n for n in f2p if ok(n)]
    reward = 0.0 if broken else (len(passed) / len(f2p) if f2p else 0.0)
    return reward, {"f2p_total": len(f2p), "f2p_passed": len(passed),
                    "p2p_total": len(p2p), "p2p_broken": broken[:20],
                    "p2p_broken_count": len(broken)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--f2p", required=True)
    ap.add_argument("--p2p", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rp = pathlib.Path(a.results)
    results = json.loads(rp.read_text()) if rp.exists() else {}
    f2p = json.loads(pathlib.Path(a.f2p).read_text())
    p2p = json.loads(pathlib.Path(a.p2p).read_text())
    reward, detail = compute_reward(results, f2p, p2p)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "reward.txt").write_text(f"{reward}\n", encoding="utf-8", newline="\n")
    (out / "details.json").write_text(json.dumps(detail, indent=2), encoding="utf-8", newline="\n")
    print(f"reward={reward} {detail}")


if __name__ == "__main__":
    main()
