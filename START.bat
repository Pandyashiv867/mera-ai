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
echo    6. Sab data ek saath seekho (ek hi model)
echo    7. Internet se nayi baatein lao (roz ki khabar)
echo    8. Photo wali yaad me photo jodo
echo    9. Shabd wala model banao (BPE training)
echo    10. Shabd wale model se chat karo
echo    11. Browser chat page kholo
echo    12. Band karo
echo.
set /p choice="Number likho aur Enter dabao: "

if "%choice%"=="1" goto chat
if "%choice%"=="2" goto now
if "%choice%"=="3" goto auto
if "%choice%"=="4" goto log
if "%choice%"=="5" goto update
if "%choice%"=="6" goto bigtrain
if "%choice%"=="7" goto daily
if "%choice%"=="8" goto photo
if "%choice%"=="9" goto bpetrain
if "%choice%"=="10" goto bpechat
if "%choice%"=="11" goto web
if "%choice%"=="12" exit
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
echo Naya menu khul raha hai, purani window band ho jayegi.
pause
start "" "%~f0"
exit

:bigtrain
echo.
echo Sab data ek saath, ek hi model me seekh raha hai.
echo Naya model nahi banega, wahi purana model aur seekhega.
python auto_learn.py --all
echo.
pause
goto menu

:daily
echo.
python daily_learn.py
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

:photo
echo.
python photo_memory.py
echo.
pause
goto menu

:bpetrain
echo.
echo Shabd wala naya model ban raha hai. Purana model safe rahega.
python train_bpe.py
echo.
pause
goto menu

:bpechat
echo.
python chat_bpe.py
echo.
pause
goto menu

:web
echo.
echo Browser me http://localhost:8765 kholo
start "" http://localhost:8765
:webloop
python web_chat.py
goto webloop
echo.
pause
goto menu
