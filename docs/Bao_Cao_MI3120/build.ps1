[CmdletBinding()]
param(
    [string] $OutputDirectory,
    [string] $BuildDirectory,
    [string] $XeLaTeXPath
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).ProviderPath
if (-not $OutputDirectory) { $OutputDirectory = $repo }
$outputParent = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$outputFile = Join-Path $outputParent 'Bao_Cao_MI3120.pdf'

if ($XeLaTeXPath) {
    $engine = (Get-Command -Name $XeLaTeXPath -CommandType Application).Source
} else {
    $command = Get-Command -Name xelatex -CommandType Application -ErrorAction SilentlyContinue
    if ($command) {
        $engine = $command.Source
    } elseif ($env:LOCALAPPDATA) {
        $candidate = Join-Path $env:LOCALAPPDATA 'Programs/MiKTeX/miktex/bin/x64/xelatex.exe'
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { $engine = $candidate }
    }
}
if (-not $engine) { throw 'XeLaTeX not found. Add it to PATH or pass -XeLaTeXPath.' }

$version = & $engine '--version' | Out-String
if ($LASTEXITCODE -ne 0) { throw 'XeLaTeX could not start.' }

$keepBuild = [bool]$BuildDirectory
if (-not $BuildDirectory) { $BuildDirectory = [IO.Path]::GetTempPath() }
$buildParent = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BuildDirectory)
New-Item -ItemType Directory -Path $buildParent -Force | Out-Null
$buildParent = (Get-Item -LiteralPath $buildParent).FullName
$runName = 'mi3120-build-' + [guid]::NewGuid().ToString('N')
$runDirectory = Join-Path $buildParent $runName
New-Item -ItemType Directory -Path $runDirectory | Out-Null

$engineArgs = @('-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error',
    '-file-line-error', "-output-directory=$runDirectory")
if ($version -match 'MiKTeX') { $engineArgs = @('--disable-installer') + $engineArgs }

function Invoke-XeLaTeX([int] $Pass) {
    $passLog = Join-Path $runDirectory "xelatex-pass-$Pass.txt"
    & $engine @engineArgs 'main.tex' *> $passLog
    if ($LASTEXITCODE -ne 0) {
        Get-Content -LiteralPath $passLog -Tail 45
        throw "XeLaTeX failed on pass $Pass."
    }
}

$finished = $false
Push-Location -LiteralPath $PSScriptRoot
try {
    Invoke-XeLaTeX 1
    Invoke-XeLaTeX 2
    Invoke-XeLaTeX 3
    $logFile = Join-Path $runDirectory 'main.log'
    $log = Get-Content -LiteralPath $logFile -Raw
    $rerun = 'Rerun to get|Please rerun LaTeX|Label\(s\) may have changed'
    if ($log -match $rerun) {
        Invoke-XeLaTeX 4
        $log = Get-Content -LiteralPath $logFile -Raw
    }
    if ($log -match $rerun -or $log -match '(?m)^(Overfull \\[hv]box|Missing character:)|undefined references|undefined citations|multiply defined') {
        throw "Unresolved references, missing glyphs or boxes beyond the page margins. See $logFile"
    }
    New-Item -ItemType Directory -Path $outputParent -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $runDirectory 'main.pdf') -Destination $outputFile -Force
    $finished = $true
    Write-Output $outputFile
} finally {
    Pop-Location
    if ($finished -and -not $keepBuild) {
        $entry = Get-Item -LiteralPath $runDirectory
        $resolved = (Resolve-Path -LiteralPath $runDirectory).ProviderPath
        $trimmedParent = $buildParent.TrimEnd([char[]]@('\', '/'))
        if ($resolved -eq $runDirectory -and $entry.Parent.FullName.TrimEnd([char[]]@('\', '/')) -eq $trimmedParent -and
            -not $entry.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
            Remove-Item -LiteralPath $resolved -Recurse -Force
        }
    } else {
        Write-Host "Build logs: $runDirectory"
    }
}
