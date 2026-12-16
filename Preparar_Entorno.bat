@echo off
setlocal
title Preparar entorno - Reliquidador ICETEX
set "PY="
python -c "import sys; sys.exit(0 if sys.version_info[:2] in ((3, 13), (3, 15)) and sys.maxsize > 2**32 else 1)" >nul 2>nul && set "PY=python"
if not defined PY py -3.15 -c "import sys; sys.exit(0 if sys.maxsize > 2**32 else 1)" >nul 2>nul && set "PY=py -3.15"
if not defined PY py -3.13 -c "import sys; sys.exit(0 if sys.maxsize > 2**32 else 1)" >nul 2>nul && set "PY=py -3.13"
if not defined PY (
  echo [FALTA] Python: se necesita Python 3.15 o 3.13 de 64 bits.
  echo Avise a soporte y vuelva a ejecutar este archivo.
  pause
  exit /b 1
)
%PY% -B "%~dp0preparar_entorno.py"
pause
