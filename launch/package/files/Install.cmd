@echo off
title GTA Project: Install
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0program\setup.ps1" -Action install
