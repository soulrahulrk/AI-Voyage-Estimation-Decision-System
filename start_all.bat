@echo off
cd /d "%~dp0"
echo Open http://127.0.0.1:8000 for the planner or http://127.0.0.1:8000/classic/ for the original form.
call "%~dp0start_backend.bat"
