$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$workspace = (Resolve-Path (Join-Path $project '..')).Path
$mysqlRoot = Join-Path $workspace 'project-management\runtime\mysql-8.4.11-winx64'
$data = Join-Path $project 'mysql-data'
New-Item -ItemType Directory -Force -Path $data | Out-Null
$mysqld = Join-Path $mysqlRoot 'bin\mysqld.exe'
$mysql = Join-Path $mysqlRoot 'bin\mysql.exe'
if (!(Test-Path (Join-Path $data 'mysql'))) { & $mysqld '--initialize-insecure' "--basedir=$mysqlRoot" "--datadir=$data" }
Start-Process -WindowStyle Hidden -FilePath $mysqld -ArgumentList "--basedir=$mysqlRoot","--datadir=$data",'--port=3306','--bind-address=127.0.0.1','--console'
Start-Sleep -Seconds 5
Get-Content -Raw (Join-Path $project 'database\mysql\001-schema.sql') | & $mysql --protocol=tcp --host=localhost --port=3306 --user=root
Get-Content -Raw (Join-Path $project 'database\mysql\002-seed.sql') | & $mysql --protocol=tcp --host=localhost --port=3306 --user=root
Get-Content -Raw (Join-Path $project 'database\mysql\003-local-user.sql') | & $mysql --protocol=tcp --host=localhost --port=3306 --user=root
Get-Content -Raw (Join-Path $project 'database\mysql\004-jbcrypt-compat.sql') | & $mysql --protocol=tcp --host=localhost --port=3306 --user=root
Write-Host 'MySQL is ready on localhost:3306.'
