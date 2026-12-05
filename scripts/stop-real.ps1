Get-Process java,mysqld,mongod -ErrorAction SilentlyContinue | Where-Object {$_.Path -match 'storeapp\\tools|project-management\\runtime'} | Stop-Process -Force
Write-Host 'Stopped portable Java/MySQL/MongoDB services.'
