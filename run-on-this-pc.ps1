$ErrorActionPreference = 'Stop'
$python = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1204-27-0_26.1204.27.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Bundled Python not found. Use the standard setup in README.md.' }
$deps = (Resolve-Path (Join-Path $PSScriptRoot '..\..\work\app_deps')).Path
$env:PYTHONPATH = $deps
Set-Location -LiteralPath $PSScriptRoot
& $python -m streamlit run (Join-Path $PSScriptRoot 'app.py') --global.developmentMode false --server.address 127.0.0.1 --server.fileWatcherType none

