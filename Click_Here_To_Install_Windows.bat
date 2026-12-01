@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul 2>&1
title JurisAtlas Turkiye (tr-legal-mcp) - Windows Kurulumu
color 0F

echo ========================================================================
echo   JurisAtlas Turkiye (tr-legal-mcp) v2.0.1 - Windows Kurulumu
echo   Salt Okunur  ^|  Ucretsiz (MIT)  ^|  Kisisel Dosyalariniza Dokunmaz
echo ========================================================================
echo.
echo  Bu tek dosya gerekli tum bilesenleri GitHub uzerinden arka planda
echo  otomatik indirir ve %%LOCALAPPDATA%%\JurisAtlas\tr-legal-mcp klasorune kurar.
echo  Ilk kurulum internet hizina gore 2-4 dakika surebilir.
echo.

set "TR_LEGAL_MCP_FROM_BAT=1"
if not defined TEMP set "TEMP=%USERPROFILE%"
set "PSEXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PSEXE%" set "PSEXE=powershell.exe"
set "SCRIPT_DIR=%~dp0"
set "LOCAL_PS1=%~dp0install.ps1"
set "TMP_PS1=%TEMP%\tr_legal_install_%RANDOM%.ps1"
set "URL=https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1"

rem Ayiklanmis yerel klasorden calistirildiysa (ZIP onizlemesi icinde degilse) yerel install.ps1 kullan
set "IN_ZIP=0"
echo "%SCRIPT_DIR%" | findstr /i "\.zip\\" >nul 2>&1
if not errorlevel 1 set "IN_ZIP=1"

if "%IN_ZIP%"=="0" if exist "%LOCAL_PS1%" goto run_local
goto download_remote

:run_local
echo [*] Yerel kurulum betigi bulundu, kurulum baslatiliyor...
"%PSEXE%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%LOCAL_PS1%" %*
set "RC=%ERRORLEVEL%"
goto finish

:download_remote
if "%IN_ZIP%"=="1" (
    echo [*] Sikistirilmis arsiv onizlemesinden acildi; guncel dosyalar GitHub'dan arka planda indiriliyor...
) else (
    echo [*] Guncel kurulum betigi GitHub uzerinden otomatik indiriliyor...
)

if exist "%TMP_PS1%" del /f /q "%TMP_PS1%" >nul 2>&1

"%PSEXE%" -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072; (New-Object Net.WebClient).DownloadFile($env:URL, $env:TMP_PS1) } catch { Write-Host ('    Indirme uyarisi: ' + $_.Exception.Message); exit 3 }"
if exist "%TMP_PS1%" findstr /c:"Install-TrLegalMcp" "%TMP_PS1%" >nul 2>&1
if exist "%TMP_PS1%" if not errorlevel 1 goto run_tmp
if exist "%TMP_PS1%" del /f /q "%TMP_PS1%" >nul 2>&1

where curl.exe >nul 2>&1
if not errorlevel 1 curl.exe -fsSL --retry 2 "%URL%" -o "%TMP_PS1%" >nul 2>&1
if exist "%TMP_PS1%" findstr /c:"Install-TrLegalMcp" "%TMP_PS1%" >nul 2>&1
if exist "%TMP_PS1%" if not errorlevel 1 goto run_tmp
if exist "%TMP_PS1%" del /f /q "%TMP_PS1%" >nul 2>&1

echo [HATA] Kurulum betigi GitHub'dan indirilemedi.
echo        Internet baglantinizi kontrol edip bu dosyaya tekrar cift tiklayin.
set "RC=1"
goto finish

:run_tmp
"%PSEXE%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%TMP_PS1%" %*
set "RC=%ERRORLEVEL%"
if exist "%TMP_PS1%" del /f /q "%TMP_PS1%" >nul 2>&1
goto finish

:finish
echo.
if "%RC%"=="0" goto success
echo ------------------------------------------------------------------------
echo  Kurulum tamamlanamadi ^(hata kodu: %RC%^).
echo  Yardim: https://github.com/jurisatlas/tr-legal-mcp
echo ------------------------------------------------------------------------
goto end

:success
echo  Kurulum tamamlandi! Yapay zeka uygulamanizi tamamen kapatip yeniden acin.

:end
echo.
echo Pencereyi kapatmak icin bir tusa basin...
pause >nul
endlocal & exit /b %RC%
