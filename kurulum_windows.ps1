# =============================================================================
# JurisAtlas Türkiye (tr-legal-mcp) — Windows PowerShell Başlatıcısı
# Sağ tık > "PowerShell ile çalıştır" veya:
#   powershell -ExecutionPolicy Bypass -File kurulum_windows.ps1
# =============================================================================
$ErrorActionPreference = 'Stop'
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch { }

$local = Join-Path $PSScriptRoot 'install.ps1'
if (Test-Path -LiteralPath $local) {
    & $local @args
} else {
    $tempRoot = try { (Get-Item -LiteralPath $env:TEMP).FullName } catch { $env:TEMP }
    $tmp = Join-Path $tempRoot ("tr_legal_install_" + [guid]::NewGuid().ToString() + ".ps1")
    try {
        $wc = New-Object Net.WebClient
        $wc.Encoding = [System.Text.Encoding]::UTF8
        $wc.DownloadFile('https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1', $tmp)
        & $tmp @args
    } catch {
        Write-Host "Kurulum betiği indirilemedi: $($_.Exception.Message)" -ForegroundColor Red
    } finally {
        try { if ($tmp -and (Test-Path -LiteralPath $tmp)) { [System.IO.File]::Delete($tmp) } } catch { }
    }
}
Write-Host ""
Read-Host "Pencereyi kapatmak için Enter tuşuna basın" | Out-Null
