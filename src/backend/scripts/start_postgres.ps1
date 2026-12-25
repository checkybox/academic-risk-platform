# Start local Scoop PostgreSQL hidden in the background (no console window).
$pgBin = Join-Path $env:USERPROFILE "scoop\apps\postgresql\current\bin"
$pgData = Join-Path $env:USERPROFILE "scoop\apps\postgresql\current\data"
$pgLog = Join-Path $env:USERPROFILE "scoop\apps\postgresql\current\postgres.log"

if (-not (Test-Path "$pgBin\pg_ctl.exe")) {
    Write-Error "Scoop PostgreSQL not found at $pgBin. Install with 'scoop install postgresql' or use 'docker compose up --build'."
    exit 1
}

& "$pgBin\pg_ctl.exe" -D $pgData status *> $null
if ($LASTEXITCODE -eq 0) {
    Write-Output "PostgreSQL is already running on 127.0.0.1:5432."
    exit 0
}

Start-Process -FilePath "$pgBin\postgres.exe" -ArgumentList @("-D", $pgData) -WindowStyle Hidden -RedirectStandardError $pgLog
Start-Sleep -Seconds 2
& "$pgBin\pg_ctl.exe" -D $pgData status
