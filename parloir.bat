@echo off
rem 0.880 : le parloir du Druide : Claude pose ses questions dans la boite (Claude outputs\parloir), le Druide y repond.
rem Le garde-fou : rien ne s ouvre sans votre accord, donne ici au clavier, pour un temps ; fermer.txt (ou cette fenetre) le ferme.
cd /d "%~dp0"
set NEM=%USERPROFILE%\.vercintorix\nemeton
set BOITE=%~dp0..\parloir
if not exist "%BOITE%" mkdir "%BOITE%"
if exist "%BOITE%\fermer.txt" del /q "%BOITE%\fermer.txt"
if not exist druide_parloir.exe if exist vtx_neuf.exe vtx_neuf.exe forger druide\parloir.vtx -o druide_parloir.exe
if not exist druide_parloir.exe echo druide_parloir.exe n est pas la : lancez d abord l essai
if not exist druide_parloir.exe goto :fin
echo Le parloir du Druide : Claude ecrit dans %BOITE%, le Druide y repond. Le journal : %NEM%\parloir.journal
set MIN=0
set /p MIN=Accord pour combien de minutes (0 : non) ? 
(echo %NEM%& echo %BOITE%& echo %MIN%)| druide_parloir.exe
:fin
pause
