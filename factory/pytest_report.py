"""Tiny pytest plugin: writes {node_id: outcome} JSON to $CTF_RESULTS.

Shipped inside every task's tests/ directory so grading does not depend on parsing
console output. Outcomes: passed | failed | error | skipped | xfailed.
"""
import json
import os

_results = {}


def pytest_runtest_logreport(report):
    nid = report.nodeid
    if report.when == "setup":
        if report.failed:
            _results[nid] = "error"
        elif report.skipped:
            _results[nid] = "xfailed" if hasattr(report, "wasxfail") else "skipped"
    elif report.when == "call":
        if hasattr(report, "wasxfail"):
            _results[nid] = "xfailed" if report.skipped else "failed"
        else:
            _results[nid] = report.outcome
    elif report.when == "teardown" and report.failed:
        _results[nid] = "error"


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get("CTF_RESULTS")
    if not path:
        return
    try:
        import click
        _results["__click_file__"] = click.__file__
    except Exception:  # pragma: no cover - import broken by an agent's edit
        _results["__click_file__"] = "IMPORT_FAILED"
    with open(path, "w") as fh:
        json.dump(_results, fh, indent=0, sort_keys=True)
