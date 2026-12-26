@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if /i "%~1"=="--check" set "EM_CHECK=1"
powershell.exe -NoProfile -Command ^
  "$ErrorActionPreference='Stop';" ^
  "if ($env:EM_CHECK -eq '1') { docker compose --profile telegram config --quiet; exit $LASTEXITCODE };" ^
  "docker info --format '{{.ServerVersion}}' 2>$null; if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop first.' };" ^
  "$secure=Read-Host 'Paste BotFather token (hidden), then press Enter' -AsSecureString;" ^
  "$env:BOT_TOKEN=[System.Net.NetworkCredential]::new('', $secure).Password.Trim();" ^
  "if ($env:BOT_TOKEN -notmatch '^\d+:[A-Za-z0-9_-]+$') { throw 'Invalid token format' };" ^
  "$bytes=New-Object byte[] 32; $rng=[Security.Cryptography.RandomNumberGenerator]::Create(); $rng.GetBytes($bytes); $rng.Dispose();" ^
  "$env:BOT_API_SECRET=[Convert]::ToBase64String($bytes); $env:MINI_APP_URL=' ';" ^
  "docker compose --profile telegram up -d --build; if ($LASTEXITCODE -ne 0) { exit 1 };" ^
  "docker compose --profile telegram ps; exit $LASTEXITCODE"
set "result=%errorlevel%"
popd
if /i "%~1"=="--check" exit /b %result%
if "%result%"=="0" (echo Open your bot in Telegram and send /start.) else (echo Startup failed. See the error above.)
pause
exit /b %result%
