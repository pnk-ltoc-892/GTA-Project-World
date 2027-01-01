@echo off
title GTA Project: Uninstall
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0program\setup.ps1" -Action uninstall
