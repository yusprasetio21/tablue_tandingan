$procs = Get-CimInstance Win32_Process -Filter "Name='chrome.exe'"
$killed = 0
foreach ($p in $procs) {
    if ($p.CommandLine -and $p.CommandLine -like '*chrome-rea-profile*') {
        try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop; $killed++ } catch {}
    }
}
Write-Output ("CHROME_CDP_KILLED: " + $killed)
