param(
    [string]$CaptureRoot = (Join-Path $PSScriptRoot 'live_runs')
)

if (-not (Test-Path -LiteralPath $CaptureRoot -PathType Container)) {
    throw "Capture directory not found: $CaptureRoot"
}

$preview = Get-ChildItem -LiteralPath $CaptureRoot -Recurse -File -Filter '*_preview.svg' |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

if ($null -eq $preview) {
    throw "No four-axis preview has been exported under: $CaptureRoot"
}

Write-Host "Opening capture preview: $($preview.FullName)"
Invoke-Item -LiteralPath $preview.FullName
