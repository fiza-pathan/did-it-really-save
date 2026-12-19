# Runs the three model checkers on the hosted Gemini model (backend "gemini" in config/models.toml).
# Asks for the Gemini API key without showing it and keeps it only in this PowerShell window;
# it is never written to a file. Extra arguments go to didsave.evaluate, e.g.:
#   & .\scripts\run_gemini.ps1 --limit 20
$ErrorActionPreference = "Stop"
if (-not $env:GEMINI_API_KEY) {
    $secure = Read-Host "Paste your Gemini API key (it will not be shown) and press Enter" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $env:GEMINI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    if (-not $env:GEMINI_API_KEY) { throw "No key was entered." }
}
& "$PSScriptRoot\..\.venv\Scripts\python.exe" -m didsave.evaluate --backends gemini --checkers simple_prompt generic_verifier checklist @args
if ($LASTEXITCODE -ne 0) { throw "didsave.evaluate failed with exit code $LASTEXITCODE" }
