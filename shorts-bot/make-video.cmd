@echo off
rem Runs make-video.ps1 without needing to change Windows' script setting.
rem   make-video.cmd            make the next video and post it
rem   make-video.cmd -NoUpload  make it only (saved in output\)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make-video.ps1" %*
