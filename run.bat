@echo off
rem FlowDictate ohne Konsolenfenster starten
set "PYTHONW="
for /f "delims=" %%p in ('where pythonw.exe 2^>nul') do if not defined PYTHONW set "PYTHONW=%%p"
if not defined PYTHONW set "PYTHONW=pythonw.exe"
start "" "%PYTHONW%" "%~dp0src\main.py"
