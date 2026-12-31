@echo off
cd /d "%~dp0frontend"
echo Original form on http://localhost:5500. Start the API with start_backend.bat first.
python -m http.server 5500 --bind 127.0.0.1
