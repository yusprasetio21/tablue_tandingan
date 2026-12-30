param([string]$Url = "https://public.tableau.com/app/discover")
$chrome = @("C:\Program Files\Google\Chrome\Application\chrome.exe",
            "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") |
          Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $chrome) { Write-Output "CHROME_NOT_FOUND"; exit 1 }
$cargs = @("--remote-debugging-port=9222",
           "--user-data-dir=C:\Users\Admin\tablue_tandingan\.chrome-rea-profile",
           "--no-first-run", "--no-default-browser-check", "--window-size=1440,900", $Url)
Start-Process -FilePath $chrome -ArgumentList $cargs -WindowStyle Minimized
Write-Output ("CHROME_STARTED url=" + $Url)
$ok = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $v = Invoke-WebRequest -Uri "http://127.0.0.1:9222/json/version" -UseBasicParsing -TimeoutSec 2
        $ok = $true; break
    } catch {}
}
Write-Output ("CDP_READY: " + $ok)
if ($ok) { Write-Output $v.Content }
