@echo off
REM Regime meter recording lane (observe only, no orders, no money).
REM Records gold / US100 efficiency ratio.
REM ASCII + CRLF on purpose: 2026-12-16 this file was UTF-8 with a Japanese
REM comment and LF-only endings, and cmd.exe exited 255 every 30 minutes
REM since 2026-10-26 without even creating its log file.
set PYTHONUTF8=1
cd /d C:\Users\user\.aurel\memory\projects\farms\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" -u regime_recorder.py >> regime_recorder.log 2>&1
