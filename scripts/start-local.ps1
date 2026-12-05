$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$workspace = (Resolve-Path (Join-Path $root '..')).Path
$py = Join-Path $workspace 'python-work\.venv\Scripts\python.exe'
if (!(Test-Path $py)) { $py = 'python' }
& $py (Join-Path $root 'scripts\init_local.py')
Start-Process -WindowStyle Hidden $py -ArgumentList (Join-Path $root 'user-service\app.py')
Start-Process -WindowStyle Hidden $py -ArgumentList (Join-Path $root 'book-service\app.py')
Start-Process -WindowStyle Hidden $py -ArgumentList (Join-Path $root 'order-service\app.py')
Write-Host 'Started user:8080, books:5001, orders:5002'
