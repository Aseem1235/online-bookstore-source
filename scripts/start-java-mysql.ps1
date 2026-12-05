$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$workspace = (Resolve-Path (Join-Path $project '..')).Path
$java = Join-Path $workspace 'tools\jdk-17.0.21.1+2'
$maven = Join-Path $workspace 'tools\apache-maven-3.10.2\bin\mvn.cmd'
$env:Path = "$java\bin;$env:Path"
$env:JAVA_HOME = $java
$env:MYSQL_JDBC_URL = 'jdbc:mysql://localhost:3306/bookstore'
$env:MYSQL_USER = 'bookstore'
$env:MYSQL_PASSWORD = 'bookstore'
$classes = Join-Path $project 'user-service\target\classes'
$mysqlJar = Join-Path $env:USERPROFILE '.m2\repository\com\mysql\mysql-connector-j\8.4.0\mysql-connector-j-8.4.0.jar'
$bcryptJar = Join-Path $env:USERPROFILE '.m2\repository\org\mindrot\jbcrypt\0.4\jbcrypt-0.4.jar'
if (!(Test-Path (Join-Path $classes 'edu\bookstore\UserService.class'))) { throw 'Build user-service first with Maven before starting it.' }
$log = Join-Path $project 'java-service.log'
$err = Join-Path $project 'java-service.err.log'
Start-Process -WindowStyle Hidden -WorkingDirectory $project -FilePath (Join-Path $java 'bin\java.exe') -ArgumentList '-cp', "$classes;$mysqlJar;$bcryptJar", 'edu.bookstore.UserService' -RedirectStandardOutput $log -RedirectStandardError $err
Write-Host 'Started Java user service on http://127.0.0.1:8080 using local MySQL.'
