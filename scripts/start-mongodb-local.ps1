$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$mongoRoot = Join-Path $project 'tools\mongodb\mongodb-win32-x86_64-windows-8.0.34'
$mongod = Join-Path $mongoRoot 'bin\mongod.exe'
$data = Join-Path $project 'mongodb-data'
if (!(Test-Path $mongod)) { throw "MongoDB portable binary not found at $mongod" }
New-Item -ItemType Directory -Force -Path $data | Out-Null
if (!(Get-NetTCPConnection -LocalPort 27017 -State Listen -ErrorAction SilentlyContinue)) {
  Start-Process -WindowStyle Hidden -FilePath $mongod -ArgumentList '--dbpath', $data, '--bind_ip', '127.0.0.1', '--port', '27017'
  Start-Sleep -Seconds 3
}
$py = Join-Path (Resolve-Path (Join-Path $project '..\python-work')).Path '.venv\Scripts\python.exe'
& $py (Join-Path $project 'scripts\init_mongodb.py')
Write-Host 'MongoDB is ready on localhost:27017.'
