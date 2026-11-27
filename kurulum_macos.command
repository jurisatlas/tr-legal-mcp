#!/usr/bin/env bash
# =============================================================================
# JurisAtlas Türkiye (tr-legal-mcp) — macOS Çift Tıklama Başlatıcısı (TR takma ad)
# =============================================================================
set -euo pipefail

on_error() {
    local exit_code=$?
    echo ""
    echo "========================================================================"
    echo "  JurisAtlas Türkiye (tr-legal-mcp) kurulumu tamamlanamadı (kod: ${exit_code})."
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
if [ -f "${SCRIPT_DIR}/Click_Here_To_Install_Mac.command" ]; then
    exec bash "${SCRIPT_DIR}/Click_Here_To_Install_Mac.command" "$@"
elif [ -f "${SCRIPT_DIR}/install.sh" ]; then
    exec bash "${SCRIPT_DIR}/install.sh" "$@"
else
    TMP_SCRIPT="$(mktemp "${TMPDIR:-/tmp}/tr-legal-install-XXXXXX")"
    trap 'rm -f "${TMP_SCRIPT}"' EXIT
    curl -fsSL "https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.sh" -o "${TMP_SCRIPT}"
    bash "${TMP_SCRIPT}" "$@"
fi
