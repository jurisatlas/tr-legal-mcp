#!/usr/bin/env bash
# =============================================================================
# JurisAtlas Türkiye (tr-legal-mcp) — macOS Çift Tıklama Başlatıcısı
# =============================================================================
set -euo pipefail

on_error() {
    local exit_code=$?
    echo ""
    echo "========================================================================"
    echo "  JurisAtlas Türkiye (tr-legal-mcp) kurulumu tamamlanamadı (kod: ${exit_code})."
    echo "  İnternet bağlantınızı kontrol edip tekrar deneyebilirsiniz."
    echo "  Yardım: https://github.com/jurisatlas/tr-legal-mcp"
    echo "========================================================================"
    echo ""
    if [ -t 0 ] || [ -r /dev/tty ]; then
        read -r -n 1 -s -p "Pencereyi kapatmak için bir tuşa basın..." _ < /dev/tty || true
        echo ""
    fi
    exit "${exit_code}"
}
trap on_error ERR

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
URL="https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.sh"

if [ -f "${SCRIPT_DIR}/install.sh" ]; then
    bash "${SCRIPT_DIR}/install.sh" "$@"
else
    TMP_SCRIPT="$(mktemp "${TMPDIR:-/tmp}/tr-legal-install-XXXXXX")"
    trap 'rm -f "${TMP_SCRIPT}"' EXIT
    if curl -fsSL "${URL}" -o "${TMP_SCRIPT}"; then
        bash "${TMP_SCRIPT}" "$@"
    else
        echo "[HATA] Kurulum betiği indirilemedi. İnternet bağlantınızı kontrol edin." >&2
        exit 1
    fi
fi

echo ""
if [ -t 0 ] || [ -r /dev/tty ]; then
    read -r -n 1 -s -p "Pencereyi kapatmak için bir tuşa basın..." _ < /dev/tty || true
    echo ""
fi
