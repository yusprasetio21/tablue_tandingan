$ErrorActionPreference = 'Continue'
$trace = 'C:\Users\Admin\AppData\Local\Temp\goose_mcp_response_lU5tTG.txt'
$assets = 'C:\Users\Admin\tablue_tandingan\tableau_analysis\scripts-discover\files\origins\a8c46a0e5d3acceffbeed262b77793a20a3bb4c532db73e3cd39f39bc98e0a6f\app\assets'
$tjs = Join-Path $assets 'Tooltip-XRHkw-oY.js'
$appjs = Join-Path $assets 'app-DLwDXDKS.js'
$cssUrl = 'https://public.tableau.com/app/assets/Tooltip-DkG31tuu.css'
$outCss = 'C:\Users\Admin\tablue_tandingan\tableau_analysis\Tooltip-DkG31tuu.css'
$traceCopy = 'C:\Users\Admin\tablue_tandingan\tableau_analysis\trace-tooltip.json'

Write-Output '=== TRACE FILE ==='
if (Test-Path $trace) {
    if (-not (Test-Path $traceCopy)) { Copy-Item $trace $traceCopy }
    $t = Get-Content -Raw $trace
    Write-Output ("trace len=" + $t.Length)
    $labels = [regex]::Matches($t, '"label":"([^"]+)"') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique
    Write-Output ("UNIQUE_LABELS: " + @($labels).Count)
    $labels | Select-Object -First 45 | ForEach-Object { Write-Output ("  " + $_) }
    $i = $t.IndexOf('Tooltip_module_default')
    if ($i -ge 0) {
        $s = [Math]::Max(0, $i - 900)
        $len = [Math]::Min(2600, $t.Length - $s)
        Write-Output '--- context around Tooltip_module_default ---'
        Write-Output $t.Substring($s, $len)
    } else { Write-Output 'Tooltip_module_default not found in trace' }
} else { Write-Output 'trace file missing' }

Write-Output ''
Write-Output '=== TOOLTIP MODULE STRINGS ==='
if (Test-Path $tjs) {
    $tt = Get-Content -Raw $tjs
    Write-Output ("file len=" + $tt.Length)
    $m = [regex]::Match($tt, 'export\s*\{[^}]*\}')
    if ($m.Success) { Write-Output ("EXPORTS: " + $m.Value) }
    $strs = [regex]::Matches($tt, '"([^"\\]{3,120})"') | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique
    Write-Output ("UNIQUE_STRINGS: " + @($strs).Count)
    $strs | Select-Object -First 220 | ForEach-Object { Write-Output ("  " + $_) }
} else { Write-Output ('missing: ' + $tjs) }

Write-Output ''
Write-Output '=== APP BUNDLE TOOLTIP USAGE ==='
if (Test-Path $appjs) {
    $app = Get-Content -Raw $appjs
    $hits = New-Object System.Collections.ArrayList
    $pos = 0
    while (($pos = $app.IndexOf('Tooltip_module_default', $pos)) -ge 0) { [void]$hits.Add($pos); $pos++ }
    Write-Output ("HITS: " + $hits.Count)
    foreach ($h in ($hits | Select-Object -First 10)) {
        $s = [Math]::Max(0, $h - 350)
        $len = [Math]::Min(800, $app.Length - $s)
        Write-Output '--- ctx ---'
        Write-Output $app.Substring($s, $len)
    }
}

Write-Output ''
Write-Output '=== FETCH TOOLTIP CSS ==='
try {
    $r = Invoke-WebRequest -Uri $cssUrl -UseBasicParsing -TimeoutSec 25
    [System.IO.File]::WriteAllText($outCss, $r.Content)
    Write-Output ("CSS_OK len=" + $r.Content.Length)
    Write-Output $r.Content
} catch {
    Write-Output ("CSS_FAIL: " + $_.Exception.Message)
}
