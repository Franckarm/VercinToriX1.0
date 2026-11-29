# 0.858c : le banc des langages : les memes programmes en C (cl /O2), en Rust (rustc -O) et en vtx (lugus forger,
# mesures/banc : dunon, les entiers de 64 bits comme le C et le Rust). Chaque programme est construit, puis lance
# cinq fois ; on garde le meilleur temps (le lancement du processus compris). Le resultat doit etre le meme partout.
# 0.859 : vtx-x64 : le code machine x86-64 ecrit par vtxc128 lui-meme (lugus forger --x64 --seul : ni Rust ni C) ;
# mandel (les flottants quaternaires de 64 bits, mesures/banc/mandel.vtx) : 0.859h, en code machine deballe (des
# doubles dans xmm, arrondis sur la grille quaternaire a chaque operation : forge/x64/qflot.s).
$ErrorActionPreference = "Continue"
$racine = Split-Path -Parent $PSScriptRoot
$src = Join-Path $racine "mesures\src"
$banc = Join-Path $racine "mesures\banc"
$lugus = Join-Path $racine "vtx-rs\target\release\lugus.exe"
$tmp = Join-Path $env:TEMP "vtx-banc"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$aCl = $null -ne (Get-Command cl -ErrorAction SilentlyContinue)
$aRustc = $null -ne (Get-Command rustc -ErrorAction SilentlyContinue)

function Mesurer($exe) {
    $meilleur = [double]::MaxValue
    $sortie = ""
    for ($k = 0; $k -lt 5; $k++) {
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        $o = & $exe 2>$null
        $sw.Stop()
        if ($sw.Elapsed.TotalMilliseconds -lt $meilleur) { $meilleur = $sw.Elapsed.TotalMilliseconds }
        $sortie = ($o | Select-Object -Last 1)
    }
    return @($meilleur, $sortie)
}

$lignes = @()
foreach ($p in @("fib", "crible", "tri", "adn", "neutrons8", "neutrons4", "mandel")) {
    $vtxsrc = Join-Path $banc "$p.vtx"
    if (-not (Test-Path $vtxsrc)) { $vtxsrc = Join-Path $src "$p.vtx" }
    $res = @{}
    if ($aCl) {
        $e = Join-Path $tmp "$p-c.exe"
        & cl /nologo /O2 (Join-Path $src "$p.c") "/Fe$e" "/Fo$tmp\$p.obj" *> $null
        if (Test-Path $e) { $res["C"] = Mesurer $e }
    }
    if ($aRustc) {
        $e = Join-Path $tmp "$p-rs.exe"
        & rustc -O -o $e (Join-Path $src "$p.rs") *> $null
        if (Test-Path $e) { $res["Rust"] = Mesurer $e }
    }
    $e = Join-Path $tmp "$p-vtx.exe"
    & $lugus forger $vtxsrc -o $e *> $null
    if (Test-Path $e) { $res["vtx"] = Mesurer $e }
    $e = Join-Path $tmp "$p-x64.exe"
    if (Test-Path $e) { Remove-Item $e }
    & $lugus forger $vtxsrc --x64 --seul -o $e *> $null
    if (Test-Path $e) { $res["vtx-x64"] = Mesurer $e }
    $txt = "banc : $p :"
    $ref = $null
    $memes = $true
    foreach ($l in @("C", "Rust", "vtx", "vtx-x64")) {
        if ($res.ContainsKey($l)) {
            $txt += " $l " + [math]::Round($res[$l][0], 1) + " ms ;"
            if ($null -eq $ref) { $ref = $res[$l][1] } elseif ($res[$l][1] -ne $ref) { $memes = $false }
        } else {
            $txt += " $l absent ;"
        }
    }
    if ($p -eq "mandel") {
        # 0.859b : les flottants : l'IEEE (C, Rust) et le quaternaire (vtx) n'arrondissent pas pareil : chaque famille
        # doit s'accorder avec elle-meme
        $iee = @(); $qua = @()
        foreach ($l in @("C", "Rust")) { if ($res.ContainsKey($l)) { $iee += $res[$l][1] } }
        foreach ($l in @("vtx", "vtx-x64")) { if ($res.ContainsKey($l)) { $qua += $res[$l][1] } }
        $ok = (($iee | Select-Object -Unique).Count -le 1) -and (($qua | Select-Object -Unique).Count -le 1)
        if ($ok) { $txt += " IEEE " + ($iee | Select-Object -First 1) + ", quaternaire " + ($qua | Select-Object -First 1) + " (deux arrondis, deux resultats ; chacun le meme dans sa famille)" }
        else { $txt += " RESULTATS DIFFERENTS dans une famille" }
    } elseif ($memes) { $txt += " le meme resultat ($ref)" } else { $txt += " RESULTATS DIFFERENTS" }
    $lignes += $txt
}
$lignes | ForEach-Object { Write-Output $_ }
