# 90-second Windows CLI demo for Click Task Factory
# Usage: powershell -ExecutionPolicy Bypass -File scripts/demo.ps1
$ErrorActionPreference = "Stop"

$Py = if (Test-Path ".venv\Scripts\python.exe") { ".\.venv\Scripts\python.exe" } else { "python" }

Write-Host "`n=== 1. Pinned starting repository (pallets/click @ 8.5.1) ===" -ForegroundColor Cyan
git -C click log -1 --format="%H %d"

Write-Host "`n=== 2. Static repo analyzer (public API surface) ===" -ForegroundColor Cyan
& $Py -c "import json; from factory.analyze import analyze; r = analyze('./click'); print(json.dumps({'n_public_symbols': r['n_public_symbols'], 'test_files_count': len(r['test_files']), 'modules': list(r['modules'].keys())}, indent=2))"

Write-Host "`n=== 3. Five validated Harbor task packages ===" -ForegroundColor Cyan
Get-ChildItem tasks -Directory | Sort-Object Name | ForEach-Object {
    Write-Host "`n[$($_.Name)]" -ForegroundColor Yellow
    Get-ChildItem $_.FullName -Recurse -File | Where-Object { $_.FullName -notmatch "__pycache__" } | ForEach-Object {
        Write-Host ("  " + $_.FullName.Replace("$PWD\", ""))
    }
}
Write-Host "`nSample task.toml (tasks/group-aliases/task.toml):" -ForegroundColor Yellow
Get-Content -Encoding utf8 tasks\group-aliases\task.toml

Write-Host "`n=== 4. Validation & mutation report (evidence/validation_report.md) ===" -ForegroundColor Cyan
Get-Content -Encoding utf8 evidence\validation_report.md

Write-Host "`n=== 5. Live Gemini LLM proposer proof (evidence/live_llm_proposer_proof.md) ===" -ForegroundColor Cyan
if (Test-Path evidence\live_llm_proposer_proof.md) {
    Get-Content -Encoding utf8 evidence\live_llm_proposer_proof.md
} else {
    Write-Host "Not yet generated; run live Gemini proposer first." -ForegroundColor DarkYellow
}
