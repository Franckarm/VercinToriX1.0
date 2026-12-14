@echo off
rem Vercintorix @V@ : @TITRE@
rem Un seul fichier a lire ensuite : essai-@V@.log. Aucun fichier temporaire ; tout se passe dans le dossier "vtx".
if "%~1"=="jouer" goto :debut
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
set MOI=%~f0
set LOG=%~dp0essai-@V@.log
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $j=New-Object IO.StreamWriter($env:LOG); & $env:MOI jouer | ForEach-Object { Write-Host $_; $j.WriteLine($_); $j.Flush() }; $j.Close()"
pause
exit /b 0

:debut
cd /d "%~dp0"
echo Vercintorix @V@
if not exist "vtx-@V@.zip" goto :sanszip
powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Expand-Archive -Force 'vtx-@V@.zip' '.'"
cd /d "%~dp0vtx"
set LUGUS=vtx-rs\target\release\lugus.exe

echo.
echo ==== 1. vtx nait de vtx (sans Rust ni Python), puis forge Ogmios et Gobatix
del /q vtx_pere.exe ogmios_vtx.exe >nul 2>&1
set PERE_RUST=
if exist vtx_neuf.exe move /y vtx_neuf.exe vtx_pere.exe >nul
if exist vtx_pere.exe echo le pere : le vtx de l'essai precedent (Rust n'a pas servi)
if exist vtx_pere.exe goto :pere
echo pas de vtx d'un essai precedent : Rust fait le premier
:rust
set PERE_RUST=1
cargo build --release --manifest-path vtx-rs\Cargo.toml --bin lugus 2>&1 | findstr /i /c:"error" /c:"Finished"
%LUGUS% forger vtxc\vtxc128.vtx --x64 --seul -o vtx_pere.exe 2>&1
:pere
if exist vtx_pere.exe vtx_pere.exe construire . 2>&1
rem 0.896 : un pere de l'essai precedent qui n'a pas construit vtx (casse, ou d'une version fautive) : Rust refait le premier
if not exist vtx_neuf.exe if not "%PERE_RUST%"=="1" (echo le pere de l'essai precedent n'a pas construit vtx : Rust refait le premier & del /q vtx_pere.exe >nul 2>&1 & goto :rust)
set PERE_RUST=
if not exist vtx_neuf.exe echo vtx_neuf.exe n'est pas la : vtx ne s'est pas construit, ou l'antivirus l'a pris
rem 0.878 : la graine sans Rust : vtx refait vtxc128.mots (les mots de Lugus du compilateur) ; identique, elle sert a la machine de Rust
del /q graine.mots >nul 2>&1
if exist vtx_neuf.exe vtx_neuf.exe graine vtxc\vtxc128.vtx -o graine.mots 2>&1
if exist graine.mots fc /b graine.mots vtx-rs\vtxc128.mots >nul && (echo la graine : identique a vtxc128.mots, elle sert a la machine de Rust & copy /y graine.mots vtx-rs\vtxc128.mots >nul) || echo la graine : DIFFERENTE de vtxc128.mots (gardee a part : graine.mots)
if exist vtx_neuf.exe vtx_neuf.exe forger ogmios\ogmios.vtx -o ogmios_vtx.exe 2>&1
if not exist travail mkdir travail
if not exist travail\essai.vtx copy /y exemples128\chute.vtx travail\essai.vtx >nul
powershell -NoProfile -Command "Start-Sleep 5"
if not exist ogmios_vtx.exe echo ogmios_vtx.exe n'est pas la : l'antivirus l'a pris, ou il n'a pas ete forge
if exist ogmios_vtx.exe echo ogmios_vtx.exe est la : l'antivirus l'a laisse
echo -- Gobatix (le modeleur), raccourci sur le Bureau
del /q gobatix.exe >nul 2>&1
if exist vtx_neuf.exe vtx_neuf.exe forger gobatix\gobatix.vtx -o gobatix.exe 2>&1
if exist gobatix.exe gobatix.exe --essai travail\ <nul 2>&1
set DOS=%CD%
if exist gobatix.exe powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Gobatix.lnk')); $s.TargetPath=(Join-Path $env:DOS 'gobatix.exe'); $s.WorkingDirectory=(Join-Path $env:DOS 'travail'); $s.Save()"
if exist ogmios_vtx.exe powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Ogmios vtx.lnk')); $s.TargetPath=(Join-Path $env:DOS 'ogmios_vtx.exe'); $q=[char]34; $s.Arguments='essai.vtx '+$q+(Join-Path $env:DOS 'vtx_neuf.exe')+$q; $s.WorkingDirectory=(Join-Path $env:DOS 'travail'); $s.Save()"
echo -- ce que l'antivirus de Windows dit avoir arrete (rien : bon signe)
powershell -NoProfile -Command "try { Get-MpThreatDetection -ErrorAction Stop | Where-Object { ($_.Resources -join ' ') -match 'vtx|ogmios|Vercintorix' } | ForEach-Object { $i=$_.ThreatID; '' + $_.InitialDetectionTime + '  ' + (Get-MpThreat -ThreatID $i).ThreatName + '  ' + ($_.Resources -join ' ') } } catch { 'pas d acces au journal de Windows Defender' }"

echo.
echo ==== 2. la machine de Rust (lugus : la carte graphique, Gutuater et le Druide du compilateur)
cargo build --release --manifest-path vtx-rs\Cargo.toml --bin lugus --bin ogmios 2>&1 | findstr /i /c:"error" /c:"Finished"
if not exist "%LUGUS%" goto :sanslugus
set EXE=%CD%\vtx-rs\target\release\ogmios.exe
if not exist "%EXE%" goto :suite
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; foreach($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))){ $s=$w.CreateShortcut((Join-Path $d 'Ogmios.lnk')); $s.TargetPath=$env:EXE; $s.WorkingDirectory=(Split-Path $env:EXE); $s.Description='Ogmios, Vercintorix'; $s.Save() }"
echo Ogmios : le raccourci est sur le Bureau
:suite

echo.
echo ==== 3. le Druide de l'utilisateur : son cube, ce qu'il sait de cette machine
rem 0.896 : Gergovie (le Vergobret par Rust) retiree ; Gergovie 2 est dans les sections du bout
set NEM=%USERPROFILE%\.vercintorix\nemeton
del /q druide_cube.exe >nul 2>&1
%LUGUS% forger druide\utilisateur.vtx --x64 --seul -o druide_cube.exe 2>&1
if exist druide_cube.exe (echo %NEM%| druide_cube.exe 2>&1) else (echo %NEM%| %LUGUS% druide\utilisateur.vtx 2>&1)
@EXTRA@
del /q *.pdb *.obj >nul 2>&1
echo.
echo ==== fini : envoyer essai-@V@.log
exit /b 0

rem ---- forger belenos\NOM.vtx, puis le jouer
:forger
del /q %~1.exe >nul 2>&1
%LUGUS% forger belenos\%~1.vtx %~2 %~3 -o %~1.exe 2>&1
if exist %~1.exe %~1.exe <nul 2>&1
if not exist %~1.exe echo %~1 n'a pas ete forge : pas de mesure
exit /b 0

rem ---- le temoin C++ : un compilateur dans la console, sinon Visual Studio
:cpp
where g++ >nul 2>&1
if not errorlevel 1 goto :gpp
where cl >nul 2>&1
if not errorlevel 1 goto :msvc
set VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe
if not exist "%VSWHERE%" exit /b 0
set VSDIR=
for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set VSDIR=%%i
if "%VSDIR%"=="" exit /b 0
if not exist "%VSDIR%\VC\Auxiliary\Build\vcvars64.bat" exit /b 0
call "%VSDIR%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
goto :msvc
:gpp
g++ -O2 -fopenmp -o gergovie_ref.exe belenos\gergovie_ref.cpp >nul 2>&1
exit /b 0
:msvc
cl /nologo /O2 /openmp /EHsc /TP belenos\gergovie_ref.cpp /Fegergovie_ref.exe >nul 2>&1
exit /b 0

:sanszip
echo le zip vtx-@V@.zip manque a cote de ce fichier
exit /b 1
:sanslugus
echo lugus.exe n'est pas construit : voir les erreurs ci-dessus
exit /b 1
