# Start local Scoop PostgreSQL detached so it stays running after closing the shell.
$pgBin = Join-Path $env:USERPROFILE "scoop\apps\postgresql\current\bin"
$pgData = Join-Path $env:USERPROFILE "scoop\apps\postgresql\current\data"

if (-not (Test-Path "$pgBin\pg_ctl.exe")) {
    Write-Error "Scoop PostgreSQL not found at $pgBin. Install with 'scoop install postgresql' or use 'docker compose up -d postgres'."
    exit 1
}

& "$pgBin\pg_ctl.exe" -D $pgData status *> $null
if ($LASTEXITCODE -eq 0) {
    Write-Output "PostgreSQL is already running on 127.0.0.1:5432."
    exit 0
}

Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine = "`"$pgBin\postgres.exe`" -D `"$pgData`""
} | Out-Null
Start-Sleep -Seconds 2
& "$pgBin\pg_ctl.exe" -D $pgData status
