# Make (and optionally post) one video on this PC, for free: Claude Code writes the script
# using your Claude subscription, so no API key is needed.
#
#   .\make-video.ps1              make the next video from prompts.txt and post it
#   .\make-video.ps1 -NoUpload    make it only (saved in output\)
#   .\make-video.ps1 -Idea "Why octopuses have three hearts"   today's own idea instead
#
# Needs the Claude Code CLI, signed in once (see README, "Free mode").
param([switch]$NoUpload, [string]$Idea)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$script = Join-Path $PSScriptRoot "script.json"
$task = Join-Path $PSScriptRoot "task.md"

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    throw "The 'claude' command isn't installed. See README, 'Free mode', step 1."
}
# An API key takes priority over your subscription, so make sure none is used here.
Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue

Remove-Item $script -ErrorAction SilentlyContinue
$ideaArgs = @()
if ($Idea) { $ideaArgs = @("--prompt", $Idea) }
& $python run.py --task-file $task --task-output $script @ideaArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Claude is writing the script..."
# Sent on standard input (as UTF-8): Windows PowerShell garbles quotes in long native arguments.
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
Get-Content $task -Raw -Encoding UTF8 |
    claude -p "Follow the instructions given on standard input exactly." --allowedTools "Write" --max-turns 5 |
    Out-Null
if (-not (Test-Path $script)) { throw "Claude didn't write script.json. Run 'claude' once to check you're signed in." }

$runArgs = @("run.py", "--script", $script) + $ideaArgs
if ($NoUpload) { $runArgs += "--no-upload" }
& $python @runArgs
exit $LASTEXITCODE
