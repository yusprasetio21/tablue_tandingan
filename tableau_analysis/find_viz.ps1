# Cari URL viz nyata dari halaman discover Tableau Public
$html = (Invoke-WebRequest -Uri "https://public.tableau.com/app/discover" -UseBasicParsing -TimeoutSec 30).Content
[System.IO.File]::WriteAllText("C:\Users\Admin\tablue_tandingan\tableau_analysis\discover.html", $html)
Write-Output ("HTML_LEN: " + $html.Length)

$m1 = [regex]::Matches($html, 'app/profile/[^"\s\\<>]+/viz/[^"\s\\<>]+') | ForEach-Object { $_.Value } | Sort-Object -Unique
Write-Output ("PROFILE_VIZ_LINKS: " + @($m1).Count)
$m1 | Select-Object -First 15 | ForEach-Object { Write-Output ("  https://public.tableau.com/" + $_) }

$m2 = [regex]::Matches($html, '/views/[^"\s\\<>]{3,100}') | ForEach-Object { $_.Value } | Sort-Object -Unique
Write-Output ("VIEWS_LINKS: " + @($m2).Count)
$m2 | Select-Object -First 15 | ForEach-Object { Write-Output ("  https://public.tableau.com" + $_) }
