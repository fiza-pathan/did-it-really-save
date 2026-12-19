# Runs the three model checkers on a hosted Claude model: backend "claude" (Sonnet) by default,
# or another Claude backend from config/models.toml with -Backend, e.g. -Backend haiku.
# Asks for the Anthropic API key without showing it and keeps it only in this PowerShell window;
# it is never written to a file. Extra arguments go to didsave.evaluate, e.g.:
#   & .\scripts\run_claude.ps1 --limit 20
#   & .\scripts\run_claude.ps1 -Backend haiku --sets c
[CmdletBinding(PositionalBinding = $false)]
param(
    [string]$Backend = "claude",
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest
)
$ErrorActionPreference = "Stop"
if (-not $env:ANTHROPIC_API_KEY) {
    $secure = Read-Host "Paste your Anthropic API key (it will not be shown) and press Enter" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $env:ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    if (-not $env:ANTHROPIC_API_KEY) { throw "No key was entered." }
}
& "$PSScriptRoot\..\.venv\Scripts\python.exe" -m didsave.evaluate --backends $Backend --checkers simple_prompt generic_verifier checklist @Rest
if ($LASTEXITCODE -ne 0) { throw "didsave.evaluate failed with exit code $LASTEXITCODE" }
