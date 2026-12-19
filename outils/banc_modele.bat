@echo off
rem Vercintorix @V@ : @TITRE@
rem Le banc seul (0.912) : vtx se reconstruit, puis le banc officiel et les vols de Gergovie 2, sans le reste de l'essai.
rem Un seul fichier a lire ensuite : banc-@V@.log ; il faut le zip vtx-@V@.zip a cote.
if "%~1"=="jouer" goto :debut
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
set MOI=%~f0
set LOG=%~dp0banc-@V@.log
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $j=New-Object IO.StreamWriter($env:LOG); & $env:MOI jouer | ForEach-Object { Write-Host $_; $j.WriteLine($_); $j.Flush() }; $j.Close()"
pause
exit /b 0

:debut
cd /d "%~dp0"
echo Vercintorix @V@ : le banc seul
if not exist "vtx-@V@.zip" goto :sanszip
powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Expand-Archive -Force 'vtx-@V@.zip' '.'"
cd /d "%~dp0vtx"
set VTX=vtx_neuf.exe

echo.
echo ==== 1. vtx nait de vtx (sans Rust ni Python)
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
if not exist travail mkdir travail
@EXTRA@

echo.
echo ==== fini : envoyer banc-@V@.log
exit /b 0

:sanszip
echo le zip vtx-@V@.zip manque a cote de ce fichier
exit /b 1
:sansvtx
echo vtx_neuf.exe n'est pas la : vtx ne s'est pas construit (voir ci-dessus), ou l'antivirus l'a pris
exit /b 1
