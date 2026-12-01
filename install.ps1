# =============================================================================
# JurisAtlas Türkiye (tr-legal-mcp) — Windows Otomatik Kurulum ve Kaldırma Betiği
#
# Kullanım (PowerShell):
#   irm https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1 | iex
#
# Kaldırma (Tek Tık / Komut Satırı):
#   $env:TR_LEGAL_MCP_UNINSTALL='1'; irm https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1 | iex
#
# Not: Bu dosya Windows PowerShell 5.1 uyumluluğu için UTF-8 BOM ile kaydedilmiştir.
# Kaynak kodu çalıştırmadan önce inceleyebilirsiniz:
#   https://github.com/jurisatlas/tr-legal-mcp/blob/main/install.ps1
# =============================================================================

param(
    [switch]$Uninstall,
    [switch]$Gui,
    [switch]$DryRun,
    [switch]$SkipLiveTest
)

$global:TrLegalInstallOk = $false

function Update-TrSessionPath {
    $segments = New-Object System.Collections.Generic.List[string]
    foreach ($cand in @(
        "$env:USERPROFILE\.local\bin",
        "$env:LOCALAPPDATA\uv",
        "$env:LOCALAPPDATA\Programs\uv",
        "$env:USERPROFILE\.cargo\bin"
    )) {
        if ($cand -and (Test-Path -LiteralPath $cand)) {
            $segments.Add($cand)
        }
    }
    foreach ($part in ($env:PATH -split ";")) {
        if ($part) { $segments.Add($part) }
    }
    $seen = @{}
    $unique = New-Object System.Collections.Generic.List[string]
    foreach ($p in $segments) {
        $norm = $p.Trim().TrimEnd("\")
        if ($norm -and -not $seen.ContainsKey($norm.ToLowerInvariant())) {
            $seen[$norm.ToLowerInvariant()] = $true
            $unique.Add($norm)
        }
    }
    $env:PATH = ($unique -join ";")
}

function Find-TrUvExecutable {
    $cands = @(
        "$env:USERPROFILE\.local\bin\uv.exe",
        "$env:USERPROFILE\.cargo\bin\uv.exe",
        "$env:LOCALAPPDATA\uv\uv.exe",
        "$env:LOCALAPPDATA\Programs\uv\uv.exe"
    )
    $cmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) { $cands = @($cmd.Source) + $cands }
    foreach ($p in $cands) {
        if ($p -and (Test-Path -LiteralPath $p)) { return $p }
    }
    return $null
}

function Install-TrLegalMcp {
    param(
        [switch]$DoUninstall,
        [switch]$UseGui,
        [switch]$IsDryRun,
        [switch]$NoLiveTest
    )

    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch { }

    $Repo = if ($env:TR_LEGAL_MCP_REPO) { $env:TR_LEGAL_MCP_REPO } else { 'jurisatlas/tr-legal-mcp' }
    $Branch = if ($env:TR_LEGAL_MCP_BRANCH) { $env:TR_LEGAL_MCP_BRANCH } else { 'main' }
    $ZipUrl = "https://codeload.github.com/$Repo/zip/refs/heads/$Branch"

    # Kalıcı kurulum dizini (%LOCALAPPDATA%\JurisAtlas\tr-legal-mcp — Downloads klasöründen bağımsız)
    if ($env:TR_LEGAL_MCP_DIR) {
        $TargetDir = $env:TR_LEGAL_MCP_DIR
    } elseif ($env:YARGI_DIR) {
        $TargetDir = $env:YARGI_DIR
    } else {
        $BaseLocal = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { Join-Path $env:USERPROFILE 'AppData\Local' }
        $TargetDir = Join-Path (Join-Path $BaseLocal 'JurisAtlas') 'tr-legal-mcp'
    }

    $env:UV_LINK_MODE = 'copy'
    $env:PYTHONIOENCODING = 'utf-8'
    $env:PYTHONUTF8 = '1'

    function Step($n, $text) { Write-Host ""; Write-Host "[$n/6] $text" -ForegroundColor Yellow }
    function Info($text)     { Write-Host "      -> $text" -ForegroundColor Cyan }
    function Ok($text)       { Write-Host "      -> OK: $text" -ForegroundColor Green }
    function Warn($text)     { Write-Host "      -> UYARI: $text" -ForegroundColor DarkYellow }

    Write-Host "========================================================================" -ForegroundColor Cyan
    Write-Host "   JurisAtlas Türkiye (tr-legal-mcp) v2.0.1 — Otomatik Kurulum (Windows)  " -ForegroundColor Cyan
    Write-Host "   Salt Okunur | Ücretsiz (MIT) | Kişisel Dosyalarınıza Dokunmaz        " -ForegroundColor Cyan
    Write-Host "========================================================================" -ForegroundColor Cyan
    Write-Host "   Kurulum klasörü: $TargetDir"

    if (-not [Environment]::Is64BitOperatingSystem) {
        throw "32-bit Windows desteklenmiyor. 64-bit Windows 10/11 gereklidir."
    }

    # Tek Tıkla Kaldırma Modu
    if ($DoUninstall -or ($env:TR_LEGAL_MCP_UNINSTALL -eq '1')) {
        Write-Host ""
        Info "JurisAtlas Türkiye (tr-legal-mcp) kaldırma modu çalıştırılıyor..."
        $VenvPython = Join-Path $TargetDir '.venv\Scripts\python.exe'
        $HelperPy = Join-Path $TargetDir 'setup_helper.py'
        if ((Test-Path -LiteralPath $VenvPython) -and (Test-Path -LiteralPath $HelperPy)) {
            $uArgs = @($HelperPy, '--dir', $TargetDir, '--uninstall')
            if ($IsDryRun) { $uArgs += '--dry-run' }
            & $VenvPython @uArgs
            if ($LASTEXITCODE -ne 0) { throw "Kaldırma betiği hata kodu $LASTEXITCODE ile sonlandı." }
            $global:TrLegalInstallOk = $true
            return
        }
        $sysPy = Get-Command python -ErrorAction SilentlyContinue
        if ($sysPy -and (Test-Path -LiteralPath $HelperPy)) {
            $uArgs = @($HelperPy, '--dir', $TargetDir, '--uninstall')
            if ($IsDryRun) { $uArgs += '--dry-run' }
            & $sysPy.Source @uArgs
            if ($LASTEXITCODE -ne 0) { throw "Kaldırma betiği hata kodu $LASTEXITCODE ile sonlandı." }
            $global:TrLegalInstallOk = $true
            return
        }
        throw "Mevcut kurulum bulunamadı ($TargetDir)."
    }

    $arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
    $PyRequest = if ($arch -eq 'ARM64') { 'cpython-3.12-windows-x86_64-none' } else { '3.12' }

    # ------------------------------------------------------------------ 1
    Step 1 "MCP kaynak dosyaları kalıcı klasöre hazırlanıyor"
    $mainPy = Join-Path $TargetDir 'mcp_server_main.py'

    $TempRoot = try { (Get-Item -LiteralPath $env:TEMP).FullName } catch { $env:TEMP }

    function Remove-TrTempSafe($pathToDelete) {
        if (-not $pathToDelete) { return }
        try {
            if ([System.IO.File]::Exists($pathToDelete)) {
                [System.IO.File]::Delete($pathToDelete)
            } elseif ([System.IO.Directory]::Exists($pathToDelete)) {
                [System.IO.Directory]::Delete($pathToDelete, $true)
            }
        } catch {
            # Gecici temizlik hatasi kurulumu kesintiye ugratmamali
        }
    }

    function Get-TrZipSource {
        $zip = Join-Path $TempRoot ("tr-legal-mcp-" + [guid]::NewGuid().ToString() + ".zip")
        $ext = Join-Path $TempRoot ("tr-legal-mcp-" + [guid]::NewGuid().ToString())
        try {
            Info "GitHub üzerinden arşiv indiriliyor ($ZipUrl)..."
            Invoke-WebRequest -Uri $ZipUrl -OutFile $zip -UseBasicParsing -ErrorAction Stop
            Info ("İndirildi: {0:N1} MB, ayıklanıyor..." -f ((Get-Item -LiteralPath $zip).Length / 1MB))
            Expand-Archive -LiteralPath $zip -DestinationPath $ext -Force -ErrorAction Stop
            $src = Get-ChildItem -LiteralPath $ext -Directory | Select-Object -First 1
            if (-not $src) { throw "İndirilen ZIP arşivi boş." }
            New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
            $srcRoot = $src.FullName.TrimEnd('\')
            Get-ChildItem -LiteralPath $srcRoot -Recurse -File -Force | ForEach-Object {
                $rel = $_.FullName.Substring($srcRoot.Length + 1)
                if ($rel -match '^(?:\.git|\.venv|__pycache__|dist|build)(?:\\|$)') { return }
                $destFile = Join-Path $TargetDir $rel
                $destParent = Split-Path -Parent $destFile
                if (-not [System.IO.Directory]::Exists($destParent)) {
                    [System.IO.Directory]::CreateDirectory($destParent) | Out-Null
                }
                [System.IO.File]::Copy($_.FullName, $destFile, $true)
            }
        } finally {
            Remove-TrTempSafe $zip
            Remove-TrTempSafe $ext
        }
    }

    # Yerel klasörden (ör. ayıklanmış ZIP) çalıştırıldıysa kaynakları kalıcı klasöre kopyala
    $localMain = if ($PSScriptRoot) { Join-Path $PSScriptRoot 'mcp_server_main.py' } else { '' }
    if ($localMain -and (Test-Path -LiteralPath $localMain)) {
        $resolvedLocal = (Resolve-Path -LiteralPath $PSScriptRoot).Path.TrimEnd('\')
        $resolvedTarget = $TargetDir.TrimEnd('\')
        if ($resolvedLocal.ToLowerInvariant() -ne $resolvedTarget.ToLowerInvariant()) {
            Info "Yerel kaynak dosyalar kalıcı klasöre kopyalanıyor..."
            New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
            Get-ChildItem -LiteralPath $PSScriptRoot -Force | Where-Object {
                $_.Name -notin @('.git', '.venv', '__pycache__', 'dist', 'build', '.pytest_cache')
            } | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination $TargetDir -Recurse -Force -ErrorAction Stop
            }
        }
    } elseif ((Test-Path -LiteralPath $mainPy) -and ($env:TR_LEGAL_MCP_SKIP_UPDATE -eq '1' -or $env:YARGI_SKIP_UPDATE -eq '1')) {
        Info "Güncelleme atlandı (mevcut dosyalar kullanılıyor)."
    } else {
        if ((Test-Path -LiteralPath $TargetDir) -and -not (Test-Path -LiteralPath $mainPy)) {
            $old = "$TargetDir.eski-" + (Get-Date -Format 'yyyyMMdd-HHmmss')
            Warn "Yarım kalmış kurulum bulundu, '$old' olarak kenara alınıyor."
            Rename-Item -LiteralPath $TargetDir -NewName (Split-Path $old -Leaf) -ErrorAction Stop
        }
        try {
            Get-TrZipSource
        } catch {
            if (Test-Path -LiteralPath $mainPy) {
                Warn "Güncelleme tamamlanamadı ($($_.Exception.Message)), mevcut yerel dosyalarla devam ediliyor."
            } else {
                throw "Kaynak dosyalar indirilemedi: $($_.Exception.Message)"
            }
        }
    }

    if (-not (Test-Path -LiteralPath $mainPy)) {
        throw "Kaynak dosyalar bulunamadı ($mainPy). İnternet bağlantınızı kontrol edin."
    }
    try { $TargetDir = (Get-Item -LiteralPath $TargetDir).FullName } catch { }
    Ok "Kaynak dosyalar hazır ($TargetDir)."

    # ------------------------------------------------------------------ 2
    Step 2 "'uv' paket yöneticisi kontrol ediliyor"
    Update-TrSessionPath
    $UvExe = Find-TrUvExecutable
    if (-not $UvExe) {
        Info "'uv' bulunamadı, resmi kaynaktan (astral.sh) yönetici izni olmadan kuruluyor..."
        $uvScript = Invoke-RestMethod -Uri 'https://astral.sh/uv/install.ps1' -UseBasicParsing -ErrorAction Stop
        Invoke-Expression $uvScript
        Update-TrSessionPath
        $UvExe = Find-TrUvExecutable
    }
    if (-not $UvExe) {
        Info "Yedek yöntem: uv doğrudan GitHub sürümünden indiriliyor..."
        $uvArch = if ($arch -eq 'ARM64') { 'aarch64' } else { 'x86_64' }
        $uvZip = Join-Path $TempRoot ("uv-" + [guid]::NewGuid().ToString() + ".zip")
        $uvDir = "$env:USERPROFILE\.local\bin"
        try {
            Invoke-WebRequest -Uri "https://github.com/astral-sh/uv/releases/latest/download/uv-$uvArch-pc-windows-msvc.zip" -OutFile $uvZip -UseBasicParsing -ErrorAction Stop
            New-Item -ItemType Directory -Force -Path $uvDir | Out-Null
            Expand-Archive -LiteralPath $uvZip -DestinationPath $uvDir -Force -ErrorAction Stop
        } finally {
            Remove-TrTempSafe $uvZip
        }
        Update-TrSessionPath
        $UvExe = Find-TrUvExecutable
    }
    if (-not $UvExe) {
        throw "'uv' kurulamadı. İnternet bağlantınızı veya kurumsal güvenlik duvarınızı kontrol edin."
    }
    $uvVer = (& $UvExe --version 2>&1)
    if ($LASTEXITCODE -ne 0) { throw "'uv --version' çalıştırılamadı." }
    Ok "$UvExe ($uvVer)"

    # ------------------------------------------------------------------ 3
    Step 3 "Microsoft Visual C++ çalışma zamanı kontrol ediliyor"
    $vcVer = $null
    foreach ($k in 'HKLM:\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
                   'HKLM:\SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\x64') {
        $v = Get-ItemProperty -Path $k -ErrorAction SilentlyContinue
        if ($v -and $v.Installed -eq 1) {
            try { $vcVer = [version]("{0}.{1}.{2}" -f $v.Major, $v.Minor, $v.Bld); break } catch { }
        }
    }
    if ($vcVer -and $vcVer -ge [version]'14.40.0') {
        Ok "Visual C++ $vcVer yüklü."
    } else {
        if ($vcVer) { Info "Visual C++ $vcVer eski." } else { Info "Visual C++ çalışma zamanı bulunamadı." }
        Info "Güncel sürüm indiriliyor (yönetici izni penceresi çıkarsa 'Evet' seçebilirsiniz)..."
        $vcExe = Join-Path $TempRoot 'vc_redist.x64.exe'
        try {
            Invoke-WebRequest -Uri 'https://aka.ms/vs/17/release/vc_redist.x64.exe' -OutFile $vcExe -UseBasicParsing -ErrorAction Stop
            $p = Start-Process -FilePath $vcExe -ArgumentList '/install', '/quiet', '/norestart' -Verb RunAs -Wait -PassThru -ErrorAction Stop
            if ($p.ExitCode -in 0, 1638, 3010) {
                Ok "Visual C++ çalışma zamanı hazır."
            } else {
                Warn "Visual C++ kurulumu kod $($p.ExitCode) ile bitti."
            }
        } catch {
            Warn "Visual C++ kurulamadı veya izin verilmedi; kuruluma devam ediliyor."
        } finally {
            Remove-TrTempSafe $vcExe
        }
    }

    # ------------------------------------------------------------------ 4
    Step 4 "İzole Python 3.12 ortamı hazırlanıyor"
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $UvExe python install --managed-python $PyRequest
        $pyCode = $LASTEXITCODE
        if ($pyCode -ne 0) {
            & $UvExe python install $PyRequest
            $pyCode = $LASTEXITCODE
        }
    } finally {
        $ErrorActionPreference = $prevPref
    }
    if ($pyCode -ne 0) { throw "Python 3.12 kurulamadı (çıkış kodu: $pyCode)." }
    Ok "Python 3.12 hazır."

    # ------------------------------------------------------------------ 5
    Step 5 "Python kütüphaneleri kuruluyor (ilk kurulumda 1–3 dakika sürebilir)"
    $VenvDir = Join-Path $TargetDir '.venv'
    $VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
    if (Test-Path -LiteralPath $VenvDir) {
        $broken = -not (Test-Path -LiteralPath $VenvPython)
        if (-not $broken) {
            $prevPref = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            try {
                & $VenvPython -c "import sys" 2>$null
                $broken = ($LASTEXITCODE -ne 0)
            } finally {
                $ErrorActionPreference = $prevPref
            }
        }
        if ($broken) {
            Info "Bozuk sanal ortam temizleniyor..."
            Remove-Item -Recurse -Force -LiteralPath $VenvDir -ErrorAction SilentlyContinue
        }
    }

    try { $TargetDir = (Get-Item -LiteralPath $TargetDir).FullName } catch { }
    $syncCode = 1
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $UvExe sync --directory $TargetDir --python $PyRequest
        $syncCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevPref
    }
    if (($syncCode -ne 0) -or -not (Test-Path -LiteralPath $VenvPython)) {
        throw "Python kütüphaneleri kurulamadı (çıkış kodu: $syncCode)."
    }
    Ok "Tüm kütüphaneler kuruldu."

    # ------------------------------------------------------------------ 6
    Step 6 "Sunucu doğrulaması ve yapay zeka asistanı yapılandırması"
    $helperArgs = @((Join-Path $TargetDir 'setup_helper.py'), '--dir', $TargetDir, '--python', $VenvPython)
    if ($UseGui -or ($env:TR_LEGAL_MCP_GUI -eq '1')) { $helperArgs += '--gui' }
    if ($IsDryRun -or ($env:TR_LEGAL_MCP_DRY_RUN -eq '1')) { $helperArgs += '--dry-run' }
    if ($NoLiveTest -or ($env:TR_LEGAL_MCP_SKIP_LIVE_TEST -eq '1')) { $helperArgs += '--skip-live-test' }

    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $VenvPython @helperArgs
        $helperCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevPref
    }

    Write-Host ""
    if ($helperCode -eq 0) {
        Write-Host "========================================================================" -ForegroundColor Green
        Write-Host "  KURULUM BAŞARIYLA TAMAMLANDI — JurisAtlas Türkiye (tr-legal-mcp)      " -ForegroundColor Green
        Write-Host "========================================================================" -ForegroundColor Green
        Write-Host "  Şimdi kullandığınız yapay zeka uygulamasını TAMAMEN kapatıp açın"
        Write-Host "  (Claude Desktop için: saat yanındaki tepsi simgesine sağ tık > Quit)."
        Write-Host "  Tek tıkla kaldırmak için: setup_helper.py --uninstall"
        Write-Host "========================================================================" -ForegroundColor Green
        $global:TrLegalInstallOk = $true
    } else {
        throw "Yapılandırma/doğrulama tamamlanamadı (çıkış kodu: $helperCode)."
    }
}

try {
    Install-TrLegalMcp -DoUninstall:$Uninstall -UseGui:$Gui -IsDryRun:$DryRun -NoLiveTest:$SkipLiveTest
} catch {
    Write-Host ""
    Write-Host "HATA: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Kurulumu tekrar çalıştırmak güvenlidir. Yardım: https://github.com/jurisatlas/tr-legal-mcp" -ForegroundColor Red
}

if (($env:TR_LEGAL_MCP_FROM_BAT -eq '1') -or ($env:YARGI_FROM_BAT -eq '1')) {
    if ($global:TrLegalInstallOk) { exit 0 } else { exit 1 }
}
