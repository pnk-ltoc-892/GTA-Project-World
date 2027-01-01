@echo off
title GTA Project: Check
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0program\setup.ps1" -Action check
