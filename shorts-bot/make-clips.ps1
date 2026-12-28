# Cut a long video into vertical clips on this PC, for free: Claude Code picks the best moments
# using your Claude subscription, so no API key is needed.
#
#   .\make-clips.ps1 C:\Videos\my-video.mp4                 one clip, posted
#   .\make-clips.ps1 C:\Videos\my-video.mp4 -Count 3 -NoUpload
#   .\make-clips.ps1 talk.mp4 -Credit "Video: Jane Doe, CC BY 4.0"   for Creative Commons videos
#
# Only use videos you made, Creative Commons videos that allow reuse (give credit), or videos
# whose owner said yes in writing. Download your own uploads from YouTube Studio.
param([Parameter(Mandatory = $true)][string]$Video, [int]$Count = 1, [string]$Credit, [switch]$NoUpload)

$ErrorActionPreference = "Stop"
$Video = (Resolve-Path $Video).Path
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$picks = Join-Path $PSScriptRoot "highlights.json"
$task = Join-Path $PSScriptRoot "task.md"

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) {
    throw "The 'claude' command isn't installed. See README, 'Free mode', step 1."
}
Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue

Remove-Item $picks -ErrorAction SilentlyContinue
& $python run.py --clip $Video --count $Count --task-file $task --task-output $picks
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Claude is picking the best moments..."
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
Get-Content $task -Raw -Encoding UTF8 |
    claude -p "Follow the instructions given on standard input exactly." --allowedTools "Write" --max-turns 5 |
    Out-Null
if (-not (Test-Path $picks)) { throw "Claude didn't write highlights.json. Run 'claude' once to check you're signed in." }

$runArgs = @("run.py", "--clip", $Video, "--count", $Count, "--highlights", $picks)
if ($Credit) { $runArgs += @("--credit", $Credit) }
if ($NoUpload) { $runArgs += "--no-upload" }
& $python @runArgs
exit $LASTEXITCODE
