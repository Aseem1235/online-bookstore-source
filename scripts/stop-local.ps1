Get-Process python -ErrorAction SilentlyContinue | Where-Object {$_.Path -and $_.Path -match 'python-work'} | Stop-Process -Force
