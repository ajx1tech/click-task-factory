"""Static repo analysis: public API surface + test layout. Feeds the proposer and the report."""
import ast
import json
import pathlib


def analyze(repo, package="src/click"):
    repo = pathlib.Path(repo)
    api = {}
    for f in sorted((repo / package).glob("*.py")):
        tree = ast.parse(f.read_text())
        items = []
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and not n.name.startswith("_"):
                items.append(f"{'class' if isinstance(n, ast.ClassDef) else 'def'} {n.name}")
        api[f.name] = items
    tests = sorted(p.name for p in (repo / "tests").glob("test_*.py"))
    return {"modules": api, "test_files": tests,
            "n_public_symbols": sum(len(v) for v in api.values())}


if __name__ == "__main__":
    import sys
    print(json.dumps(analyze(sys.argv[1]), indent=1))
