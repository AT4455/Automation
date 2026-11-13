@echo off
cd /d C:\Automation
C:\Automation\venv\Scripts\python.exe worker.py --once >> C:\Automation\worker.log 2>&1