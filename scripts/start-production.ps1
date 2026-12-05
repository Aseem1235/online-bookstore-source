$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$workspace = (Resolve-Path (Join-Path $project '..')).Path
$py = Join-Path $workspace 'python-work\.venv\Scripts\python.exe'
$env:AUTH_DB_BACKEND = 'mysql'
$env:BOOK_DB_BACKEND = 'mongodb'
$env:ORDER_DB_BACKEND = 'mysql'
$env:MYSQL_URL = 'mysql+pymysql://bookstore:bookstore@127.0.0.1:3306/bookstore'
$env:MONGO_URL = 'mongodb://127.0.0.1:27017'
$env:MONGO_DB_NAME = 'bookstore'
Start-Process -WindowStyle Hidden -WorkingDirectory $project -FilePath $py -ArgumentList (Join-Path $project 'book-service\app.py') -RedirectStandardOutput (Join-Path $project 'book-service.log') -RedirectStandardError (Join-Path $project 'book-service.err.log')
Start-Process -WindowStyle Hidden -WorkingDirectory $project -FilePath $py -ArgumentList (Join-Path $project 'order-service\app.py') -RedirectStandardOutput (Join-Path $project 'order-service.log') -RedirectStandardError (Join-Path $project 'order-service.err.log')
& (Join-Path $project 'scripts\start-java-mysql.ps1')
Write-Host 'Started production services: Java/MySQL auth, Flask/MongoDB catalog, Flask/MySQL orders.'
