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
set VTX=vtx_neuf.exe

echo.
echo ==== 1. vtx nait de vtx (sans Rust ni Python), puis forge Ogmios et Gobatix
del /q vtx_pere.exe ogmios_vtx.exe >nul 2>&1
set GRAINE_PRISE=
if exist vtx_neuf.exe move /y vtx_neuf.exe vtx_pere.exe >nul
if exist vtx_pere.exe echo le pere : le vtx de l'essai precedent
if exist vtx_pere.exe goto :pere
:graine
rem 0.907 : sans vtx d'un essai precedent, la graine du paquet (vtx forge par vtx, chez Claude) est le pere
set GRAINE_PRISE=1
if not exist graine\vtx_graine.exe goto :sansvtx
echo le pere : la graine du paquet (graine\vtx_graine.exe)
copy /y graine\vtx_graine.exe vtx_pere.exe >nul
:pere
if exist vtx_pere.exe vtx_pere.exe construire . 2>&1
if not exist vtx_neuf.exe if not "%GRAINE_PRISE%"=="1" (echo le pere de l'essai precedent n'a pas construit vtx : la graine du paquet prend la suite & del /q vtx_pere.exe >nul 2>&1 & goto :graine)
set GRAINE_PRISE=
if not exist vtx_neuf.exe goto :sansvtx
vtx_neuf.exe version 2>&1
rem 0.945 : le vtx.exe d'avant la grammaire (Ogmios le prenait) : garde sous un autre nom, le neuf a sa place
if exist vtx.exe if not exist vtx_ancien.exe move /y vtx.exe vtx_ancien.exe >nul
copy /y vtx_neuf.exe vtx.exe >nul && echo vtx.exe : le neuf (l'ancien, s'il y en avait un : vtx_ancien.exe)
rem 0.878 : la graine des mots : vtx refait vtxc128.mots ; comparee a celle du depot (un temoin, plus rien ne s'en sert)
del /q graine.mots >nul 2>&1
vtx_neuf.exe graine vtxc\vtxc128.vtx -o graine.mots 2>&1
if exist graine.mots fc /b graine.mots vtx-rs\vtxc128.mots >nul && echo la graine des mots : identique a celle du depot || echo la graine des mots : DIFFERENTE de celle du depot
vtx_neuf.exe forger ogmios\ogmios.vtx -o ogmios_vtx.exe 2>&1
if not exist travail mkdir travail
if not exist travail\essai.vtx copy /y exemples128\chute.vtx travail\essai.vtx >nul
powershell -NoProfile -Command "Start-Sleep 5"
if not exist ogmios_vtx.exe echo ogmios_vtx.exe n'est pas la : l'antivirus l'a pris, ou il n'a pas ete forge
if exist ogmios_vtx.exe echo ogmios_vtx.exe est la : l'antivirus l'a laisse
echo -- Gobatix (le modeleur), raccourci sur le Bureau
del /q gobatix.exe >nul 2>&1
vtx_neuf.exe forger gobatix\gobatix.vtx -o gobatix.exe 2>&1
if not exist travail mkdir travail
if exist gobatix.exe gobatix.exe --potion gobatix\recettes\casque.potion travail\casque <nul 2>&1
if exist travail\casque.png echo travail\casque.png est la
set DOS=%CD%
if exist gobatix.exe powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Gobatix.lnk')); $s.TargetPath=(Join-Path $env:DOS 'gobatix.exe'); $s.WorkingDirectory=(Join-Path $env:DOS 'travail'); $s.Save()"
if exist ogmios_vtx.exe powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Ogmios vtx.lnk')); $s.TargetPath=(Join-Path $env:DOS 'ogmios_vtx.exe'); $s.Arguments=''; $s.WorkingDirectory=(Join-Path $env:DOS 'travail'); $s.Save()"
echo -- ce que l'antivirus de Windows dit avoir arrete (rien : bon signe)
powershell -NoProfile -Command "try { Get-MpThreatDetection -ErrorAction Stop | Where-Object { ($_.Resources -join ' ') -match 'vtx|ogmios|Vercintorix' } | ForEach-Object { $i=$_.ThreatID; '' + $_.InitialDetectionTime + '  ' + (Get-MpThreat -ThreatID $i).ThreatName + '  ' + ($_.Resources -join ' ') } } catch { 'pas d acces au journal de Windows Defender' }"

echo.
echo ==== 2. plus de Rust (0.907) : rien n'est construit par Rust ; chaque programme de l'essai est forge par vtx_neuf.exe
echo (l'Ogmios de Rust n'est plus reconstruit : son raccourci, s'il existe, garde l'ancien)

echo ==== 3. le Druide de l'utilisateur : son cube, ce qu'il sait de cette machine
rem 0.896 : Gergovie (le Vergobret par Rust) retiree ; Gergovie 2 est dans les sections du bout
set NEM=%USERPROFILE%\.vercintorix\nemeton
del /q druide_cube.exe >nul 2>&1
%VTX% forger druide\utilisateur.vtx -o druide_cube.exe 2>&1
if exist druide_cube.exe (echo %NEM%| druide_cube.exe 2>&1)
@EXTRA@
del /q *.pdb *.obj >nul 2>&1
echo.
echo ==== fini : envoyer essai-@V@.log
exit /b 0

rem ---- forger belenos\NOM.vtx, puis le jouer
:forger
del /q %~1.exe >nul 2>&1
%VTX% forger belenos\%~1.vtx -o %~1.exe 2>&1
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
:sansvtx
echo vtx_neuf.exe n'est pas la : vtx ne s'est pas construit (voir ci-dessus), ou l'antivirus l'a pris
exit /b 1
