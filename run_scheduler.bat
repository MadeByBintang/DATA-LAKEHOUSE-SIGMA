@echo off
REM ==========================================
REM  DATA-LAKEHOUSE-SIGMA BACKGROUND SCHEDULER
REM ==========================================

cd /d %~dp0

REM Aktifkan virtual environment
call venv\Scripts\activate

REM Loop scheduler
:loop
echo ========================================== >> scheduler.log
echo [%date% %time%] START SCHEDULER >> scheduler.log

echo [%date% %time%] Fetching WEATHER data... >> scheduler.log
python data\api-cuaca.py >> scheduler.log 2>&1

echo [%date% %time%] Fetching PROMO data... >> scheduler.log
python data\promo-scrape.py >> scheduler.log 2>&1

echo [%date% %time%] Scheduler sleeping (30 minutes)... >> scheduler.log
timeout /t 1800 /nobreak >> scheduler.log

goto loop
