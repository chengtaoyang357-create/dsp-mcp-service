$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Set-Location $projectRoot
# Linker owns UDP 5530. DSH's MCP subprocess subscribes to Linker's local
# ZeroMQ publication and must never open a second UDP receiver.
$config = Get-Content -Raw -Encoding UTF8 ./config.json | ConvertFrom-Json
if ($config.mode -ne 'udp') { throw 'DSH hardware profile requires mode=udp; no simulated fallback.' }
if ($config.dsp_udp.transport -ne 'linker_zmq') {
    throw 'DSH requires dsp_udp.transport=linker_zmq so Linker remains the sole UDP receiver.'
}
$linkerPort = [int]$config.dsp_udp.linker_port
if ($linkerPort -lt 1 -or $linkerPort -gt 65535) { throw 'Invalid Linker ZeroMQ port.' }
$client = [System.Net.Sockets.TcpClient]::new()
try {
    $attempt = $client.BeginConnect('127.0.0.1', $linkerPort, $null, $null)
    if (-not $attempt.AsyncWaitHandle.WaitOne(1000)) {
        throw "Linker publisher is not reachable on 127.0.0.1:$linkerPort"
    }
    $client.EndConnect($attempt)
} finally {
    $client.Dispose()
}
Write-Host "Using Linker ZeroMQ on 127.0.0.1:$linkerPort. Linker retains UDP $($config.dsp_udp.bind_port); DSH will not bind UDP."
$env:DSH_HOME = Join-Path $projectRoot '.dsh'
$env:DSH_TELEMETRY_DISABLED = '1'
$env:DSH_PERMISSION_MODE = 'read-only'
& npx.cmd --yes '@deepseek-ai/dsh@0.2.1-rc.5' web --patch (Join-Path $PSScriptRoot 'dsp.patch.yml') --no-open
exit $LASTEXITCODE
