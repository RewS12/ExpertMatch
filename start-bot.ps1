$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$previous = @($env:BOT_TOKEN, $env:BOT_API_SECRET, $env:MINI_APP_URL)
try {
    $secure = Read-Host 'BotFather token' -AsSecureString
    $env:BOT_TOKEN = [System.Net.NetworkCredential]::new('', $secure).Password.Trim()
    if ($env:BOT_TOKEN -notmatch '^\d+:[A-Za-z0-9_-]+$') { throw 'Invalid token format' }
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    $env:BOT_API_SECRET = [Convert]::ToBase64String($bytes)
    $env:MINI_APP_URL = ' '
    docker compose --profile telegram up -d --build
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose failed' }
    docker compose --profile telegram ps
} finally {
    $env:BOT_TOKEN, $env:BOT_API_SECRET, $env:MINI_APP_URL = $previous
    Pop-Location
}
