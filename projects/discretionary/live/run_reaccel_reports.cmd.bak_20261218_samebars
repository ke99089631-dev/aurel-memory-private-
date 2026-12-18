@echo off
rem AI再加速 地合い別(紙)＋肥料デモ成績(台帳)の日次レポート。2026-10-24 会長GO(次の一手②)。読取のみ・発注なし。
set PYTHONUTF8=1
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" reaccel_regime_forward.py >> reaccel_reports.log 2>&1
cd /d C:\Users\user\.aurel\memory\projects\fertilizer\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" fert_reaccel_stats.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1

cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
rem deadrange_label v1 (2026-11-10 chairman GO, observation label only, read-only)
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" deadrange_label.py >> reaccel_reports.log 2>&1
rem R-05 danger gauge (2026-11-17 chairman GO, read-only, paper net R x3)
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" danger_gauge.py >> reaccel_reports.log 2>&1
rem Farm A money-based scoring (2026-11-28 chairman GO, read-only, R is diagnostic only)
cd /d C:\Users\user\.aurel\memory\projects\farms\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" farm_a_money_report.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Preserve demo SL/TP closes before the 45-day window drops them (2026-11-28, append-only, read-only source)
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" demo_closes_archive.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Lane health check - alarm when a lane silently stops (2026-11-28 chairman GO)
cd /d C:\Users\user\.aurel\bin
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" lane_health.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Outer vs mid wall monthly, observation only (2026-11-28, read-only)
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" wall_kind_monthly.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Gate A-2 replay check - do the saved inputs reproduce wall and firing one by one (2026-11-29 chairman GO)
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" box_replay_check.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1

rem R-08 shadow - what if we skipped bets whose planned reward is smaller than the stop (2026-12-01 chairman GO). Read-only, we still fire every setup.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" tpgate_shadow.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem R-10 width lane shadow - wide box vs narrow box, forward only from 2026-12-02 (prereg PREREG-WIDTH-2026-12-01.md). Read-only, firing unchanged.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" widthlane_shadow.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Real-money view of the paper score - per-trade measured spread + commission, plus a bad-day column (2026-12-02 chairman GO). Read-only, nothing is overwritten.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" real_money_pnl.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Combined gate view - trend-avoid (R-01) plus drop-bad-bets (R-08), real-money cost (2026-12-02 chairman question). Read-only, firing unchanged.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" combo_gate_report.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Gate watchdog - prints the R-01 trend-gate and R-08 bad-bet milestones every day and emits the verdict the moment a gate is reached (2026-12-06 chairman GO on the reworded R-01 exit). Read-only, firing unchanged.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" gate_status.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Data freshness gaps - minutes when the engines refused to act on stale bars (2026-12-11 chairman GO). Read-only.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" data_gap_report.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem touch2sb (chairman main recipe) demo score - this lane had no daily table until 2026-12-17. Read-only.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" t2sb_report.py >> C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log 2>&1
rem Order tickets - proof that the order was decided BEFORE the fill bar (2026-12-17 chairman GO). Read-only.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlowenv\Scripts\python.exe" order_ticket.py >> C:\Users\user\.aurel\memory\projects\discretionary\liveeaccel_reports.log 2>&1
rem Money scoring - paper reaccel in money, not R (2026-12-17 chairman GO). Read-only.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" money_score.py >> "C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log" 2>&1
rem Money scoring part 2 - chairman discretionary + gold demo (2026-12-17 chairman GO). Read-only.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" money_score_2.py >> "C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log" 2>&1
rem R-09b sizing A/B - same trades, actual lot vs equal risk (2026-12-18 chairman GO). Read-only, executor untouched.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\live
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" sizing_ab.py >> "C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log" 2>&1
rem Paper lane split - late-recorded bars kept in a separate column (2026-12-18 chairman GO). Read-only.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\tmp
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" paper_split_audit.py >> "C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log" 2>&1
rem Same-bars reconciliation - broker live bars vs paper ledger, per trade (2026-12-18). Read-only.
cd /d C:\Users\user\.aurel\memory\projects\discretionary\tmp
"C:\Users\user\ImperialFlow\venv\Scripts\python.exe" samebars_recon.py >> "C:\Users\user\.aurel\memory\projects\discretionary\live\reaccel_reports.log" 2>&1
