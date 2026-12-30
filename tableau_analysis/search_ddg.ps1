param([string]$Query = "site:public.tableau.com/views superstore")
$enc = [System.Uri]::EscapeDataString($Query)
$url = "https://html.duckduckgo.com/html/?q=" + $enc
try {
    $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 25 -UserAgent "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
} catch {
    Write-Output ("DDG_FAIL: " + $_.Exception.Message); exit 1
}
$links = [regex]::Matches($r.Content, 'uddg=([^&"]+)') |
    ForEach-Object { [System.Uri]::UnescapeDataString($_.Groups[1].Value) } |
    Where-Object { $_ -like "*public.tableau.com*" } |
    Select-Object -Unique -First 15
Write-Output ("RESULTS: " + @($links).Count)
$links | ForEach-Object { Write-Output ("  " + $_) }
