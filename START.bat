@echo off
title MeraAI
cd /d "%~dp0"

:menu
cls
echo =====================================
echo    MeraAI - Tumhara Apna AI
echo =====================================
echo.
echo    1. Chat karo
echo    2. Abhi train karo (Train right now)
echo    3. Background seekhna chalu karo
echo       (har 5 minute me khud seekhega)
echo    4. Training log dekho
echo       (kab kya train hua)
echo    5. Update check karo (auto download)
echo    6. Badi data file se train karo (big_data.txt)
echo    7. Band karo
echo.
set /p choice="Number likho aur Enter dabao: "

if "%choice%"=="1" goto chat
if "%choice%"=="2" goto now
if "%choice%"=="3" goto auto
if "%choice%"=="4" goto log
if "%choice%"=="5" goto update
if "%choice%"=="6" goto bigtrain
if "%choice%"=="7" exit
goto menu

:chat
echo.
python chat.py
echo.
pause
goto menu

:now
echo.
python auto_learn.py --once
echo.
pause
goto menu

:auto
echo.
echo Background seekhna alag window me shuru ho raha hai.
echo Wo window chhoti (minimized) rahegi, tum chat karte raho.
echo Us window ko band mat karna, warna seekhna ruk jayega.
start /min "MeraAI Background Seekhna" python auto_learn.py
echo.
echo Ho gaya. Ab menu se 1 dabakar chat shuru karo.
pause
goto menu

:update
echo.
python update.py
echo.
pause
goto menu

:bigtrain
echo.
echo Badi file se training shuru ho rahi hai. Isme samay lagega.
echo Purane model ka backup pehle bana lo to achha rahega.
python train.py --data big_data.txt --iters 3000
echo.
pause
goto menu

:log
echo.
if exist auto_learn.log (
    type auto_learn.log
) else (
    echo Abhi tak koi training log nahi hai.
    echo Pehle menu se 3 dabakar background seekhna chalu karo.
)
echo.
pause
goto menu
