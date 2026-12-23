@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
title MamiAI v10.5 - EXE Oluşturucu

echo =============================================
echo   MamiAI v10.5 - Windows EXE Oluşturma
echo =============================================
echo.

set "PY="
python --version >nul 2>nul
if not errorlevel 1 set "PY=python"
if not defined PY (
  py -3 --version >nul 2>nul
  if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
  echo [HATA] Python bulunamadı!
  echo Lütfen Python 3'ü https://www.python.org/downloads/ adresinden kurun.
  echo Kurulumda "Add python.exe to PATH" seçeneğini işaretleyin.
  echo.
  pause
  exit /b 1
)

if not exist "mami_gui-v10.5.py" (
  echo [HATA] mami_gui-v10.5.py bulunamadı.
  echo Bu dosyayı build_exe.bat ile aynı klasörde tutun.
  echo.
  pause
  exit /b 1
)

echo [1/4] Python sürümü kontrol ediliyor...
%PY% --version
echo.

echo [2/4] pip güncelleniyor...
%PY% -m pip install --upgrade pip
if errorlevel 1 (
  echo [HATA] pip güncellenemedi. İnternet bağlantınızı kontrol edin.
  echo.
  pause
  exit /b 1
)
echo.

echo [3/4] Gerekli paketler kuruluyor (requirements.txt)...
if exist "requirements.txt" (
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo [UYARI] Bazı paketler kurulamadı ^(ör. internet yoksa veya wheel yoksa^).
    echo         Kurulum devam ediyor; sesli komut için gerekli paketler:
    echo         %PY% -m pip install SpeechRecognition sounddevice
    echo.
  )
) else (
  %PY% -m pip install SpeechRecognition sounddevice
)
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 (
  echo [HATA] PyInstaller kurulamadı. İnternet bağlantınızı kontrol edin.
  echo.
  pause
  exit /b 1
)
echo.

echo [4/4] EXE oluşturuluyor... Bu işlem 2-5 dakika sürebilir.
echo.
%PY% -c "import pyaudio" >nul 2>nul
if not errorlevel 1 goto pyinstaller_pyaudio

echo PyAudio kurulu değil; EXE sounddevice ile oluşturulacak.
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name MamiAI ^
  --collect-all edge_tts ^
  --collect-all google.genai ^
  --collect-all speech_recognition ^
  --collect-all sounddevice ^
  --hidden-import speech_recognition ^
  --hidden-import sounddevice ^
  --hidden-import psutil ^
  --hidden-import PIL ^
  mami_gui-v10.5.py
if errorlevel 1 goto exe_hata
goto exe_tamam

:pyinstaller_pyaudio
echo PyAudio kurulu; EXE sounddevice + PyAudio yedeği ile oluşturulacak.
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name MamiAI ^
  --collect-all edge_tts ^
  --collect-all google.genai ^
  --collect-all speech_recognition ^
  --collect-all sounddevice ^
  --collect-all pyaudio ^
  --hidden-import speech_recognition ^
  --hidden-import sounddevice ^
  --hidden-import pyaudio ^
  --hidden-import psutil ^
  --hidden-import PIL ^
  mami_gui-v10.5.py
if errorlevel 1 goto exe_hata
goto exe_tamam

:exe_hata
echo.
echo [HATA] EXE oluşturulamadı. Yukarıdaki hata mesajına bakın.
echo.
pause
exit /b 1

:exe_tamam
if not exist "dist\MamiAI.exe" (
  echo.
  echo [HATA] İşlem bitti ama dist\MamiAI.exe bulunamadı.
  echo.
  pause
  exit /b 1
)

echo.
echo =============================================
echo   TAMAM! EXE hazır:
echo   %CD%\dist\MamiAI.exe
echo =============================================
echo.
echo Bu dosyayı istediğiniz yere kopyalayıp çift tıklayarak çalıştırabilirsiniz.
echo Sesli komut için bilgisayarda çalışan bir mikrofon olmalı.
echo.
pause
exit /b 0
