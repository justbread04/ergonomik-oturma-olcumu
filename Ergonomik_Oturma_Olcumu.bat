@echo off
rem Ergonomik Oturma Olcumu - cift tiklayinca programi baslatir.
rem Bu dosya hangi klasordeyse orada calisir.
cd /d "%~dp0"
title Ergonomik Oturma Olcumu

set "PYTHON_KOMUTU=python"
where python >nul 2>nul || set "PYTHON_KOMUTU=py"

%PYTHON_KOMUTU% main.py

rem Program hatayla kapanirsa pencere hemen kapanmasin, mesaj okunabilsin.
if errorlevel 1 (
    echo.
    echo Program bir hatayla kapandi. Yukaridaki mesaja bak.
    pause
)
