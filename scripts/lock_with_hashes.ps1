Param(
    [string]$Requirements = "requirements.txt",
    [string]$Output = "requirements-hashes.txt",
    [string]$Wheelhouse = ".wheelhouse"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Root = (Resolve-Path (Join-Path $PSScriptRoot ".."))
$reqPath = Join-Path $Root $Requirements
$outPath = Join-Path $Root $Output
$wheelPath = Join-Path $Root $Wheelhouse

if (-not (Test-Path $wheelPath)) {
    New-Item -ItemType Directory -Path $wheelPath | Out-Null
}

python -m pip install --upgrade pip
python -m pip download --no-binary=:all: --dest $wheelPath -r $reqPath

$lines = Get-Content $reqPath
$outputLines = @()

foreach ($line in $lines) {
    if ([string]::IsNullOrWhiteSpace($line) -or $line.Trim().StartsWith('#')) { continue }
    $pkg = ($line.Split('#')[0]).Trim()
    if (-not $pkg) { continue }
    $hashes = @()
    Get-ChildItem $wheelPath | Where-Object { $_.Name -like "$($pkg.Split('=')[0])*" } | ForEach-Object {
        $bytes = Get-FileHash -Path $_.FullName -Algorithm SHA256
        $hashes += "--hash=sha256:$($bytes.Hash.ToLower())"
    }
    $outputLines += ("$pkg " + ($hashes -join ' ')).Trim()
}

Set-Content -Path $outPath -Value $outputLines -NoNewline
Write-Host "Archivo generado: $outPath"
