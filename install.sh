#!/usr/bin/env bash
# =============================================================================
# JurisAtlas Türkiye (tr-legal-mcp) — macOS / Linux Kurulum & Kaldırma Betiği
#
# Kullanım:
#   curl -fsSL https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.sh | bash
#
# Tek Tık / Komut Satırı Kaldırma:
#   curl -fsSL https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.sh | bash -s -- --uninstall
#
# Kaynak kodu inceleyin: https://github.com/jurisatlas/tr-legal-mcp/blob/main/install.sh
# =============================================================================

tr_legal_install() {
    set -euo pipefail

    local BOLD='\033[1m' CYAN='\033[0;36m' GREEN='\033[0;32m' YELLOW='\033[0;33m' RED='\033[0;31m' NC='\033[0m'
    step() { printf "\n${YELLOW}[%s/5] %s${NC}\n" "$1" "$2"; }
    info() { printf "      -> %s\n" "$1"; }
    ok()   { printf "${GREEN}      -> OK: %s${NC}\n" "$1"; }
    warn() { printf "${YELLOW}      -> UYARI: %s${NC}\n" "$1"; }
    fail() { printf "\n${RED}${BOLD}HATA: %s${NC}\n" "$1" >&2; printf "${RED}Kurulumu tekrar çalıştırmak güvenlidir. Yardım: https://github.com/jurisatlas/tr-legal-mcp${NC}\n" >&2; return 1; }

    local DO_UNINSTALL=0 USE_GUI=0 DRY_RUN=0 SKIP_LIVE=0
    local arg
    for arg in "$@"; do
        case "$arg" in
            --uninstall) DO_UNINSTALL=1 ;;
            --gui) USE_GUI=1 ;;
            --dry-run) DRY_RUN=1 ;;
            --skip-live-test) SKIP_LIVE=1 ;;
        esac
    done

    local REPO="${TR_LEGAL_MCP_REPO:-jurisatlas/tr-legal-mcp}"
    local BRANCH="${TR_LEGAL_MCP_BRANCH:-main}"
    local TAR_URL="https://codeload.github.com/${REPO}/tar.gz/refs/heads/${BRANCH}"
    local TARGET_DIR="${TR_LEGAL_MCP_DIR:-${YARGI_DIR:-$HOME/.jurisatlas/tr-legal-mcp}}"
    export UV_LINK_MODE=copy PYTHONIOENCODING=utf-8 PYTHONUTF8=1

    printf "${CYAN}${BOLD}========================================================================${NC}\n"
    printf "${CYAN}${BOLD}   JurisAtlas Türkiye (tr-legal-mcp) v2.0 — Kurulum (macOS/Linux)${NC}\n"
    printf "${CYAN}${BOLD}   Salt Okunur | Ücretsiz (MIT) | Kişisel Dosyalarınıza Dokunmaz${NC}\n"
    printf "${CYAN}${BOLD}========================================================================${NC}\n"
    echo "   Kurulum klasörü: $TARGET_DIR"

    if [ "$DO_UNINSTALL" = "1" ] || [ "${TR_LEGAL_MCP_UNINSTALL:-0}" = "1" ]; then
        info "Kaldırma (Uninstall) modu başlatılıyor..."
        local VPY="$TARGET_DIR/.venv/bin/python"
        local HELPER="$TARGET_DIR/setup_helper.py"
        local UNINST_ARGS=("--dir" "$TARGET_DIR" "--uninstall")
        [ "$DRY_RUN" = "1" ] && UNINST_ARGS+=("--dry-run")
        if [ -x "$VPY" ] && [ -f "$HELPER" ]; then
            "$VPY" "$HELPER" "${UNINST_ARGS[@]}"
            return $?
        elif command -v python3 >/dev/null 2>&1 && [ -f "$HELPER" ]; then
            python3 "$HELPER" "${UNINST_ARGS[@]}"
            return $?
        else
            fail "Mevcut kurulum bulunamadı ($TARGET_DIR)."
            return 1
        fi
    fi

    fetch_tarball() {
        local tmp src
        tmp="$(mktemp -d "${TMPDIR:-/tmp}/tr-legal-mcp-XXXXXX")" || return 1
        info "GitHub üzerinden arşiv indiriliyor..."
        if ! curl -fL --progress-bar "$TAR_URL" -o "$tmp/src.tar.gz" </dev/null; then
            rm -rf "$tmp"
            return 1
        fi
        mkdir -p "$tmp/x" "$TARGET_DIR"
        if ! tar -xzf "$tmp/src.tar.gz" -C "$tmp/x"; then
            rm -rf "$tmp"
            return 1
        fi
        src="$(find "$tmp/x" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
        cp -R "$src/." "$TARGET_DIR/"
        rm -rf "$tmp"
    }

    # ------------------------------------------------------------------ 1
    step 1 "MCP kaynak dosyaları kalıcı klasöre hazırlanıyor"
    local SCRIPT_DIR=""
    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
        SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    fi

    if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/mcp_server_main.py" ]; then
        mkdir -p "$TARGET_DIR"
        if [ "$SCRIPT_DIR" != "$TARGET_DIR" ]; then
            info "Yerel kaynak dosyalar kalıcı klasöre kopyalanıyor..."
            tar -C "$SCRIPT_DIR" --exclude='.git' --exclude='.venv' --exclude='__pycache__' --exclude='dist' --exclude='build' -cf - . | tar -C "$TARGET_DIR" -xf -
        fi
    elif [ -f "$TARGET_DIR/mcp_server_main.py" ] && [ "${TR_LEGAL_MCP_SKIP_UPDATE:-${YARGI_SKIP_UPDATE:-0}}" = "1" ]; then
        info "Güncelleme atlandı (mevcut dosyalar kullanılıyor)."
    else
        if [ -d "$TARGET_DIR" ] && [ ! -f "$TARGET_DIR/mcp_server_main.py" ]; then
            local OLD="${TARGET_DIR}.eski-$(date +%Y%m%d-%H%M%S)"
            warn "Yarım kalmış kurulum bulundu, '$OLD' olarak kenara alınıyor."
            mv "$TARGET_DIR" "$OLD"
        fi
        if ! fetch_tarball; then
            if [ -f "$TARGET_DIR/mcp_server_main.py" ]; then
                warn "Güncelleme indirilemedi, mevcut yerel dosyalarla devam ediliyor."
            else
                fail "Kaynak dosyalar indirilemedi. İnternet bağlantınızı kontrol edin."
                return 1
            fi
        fi
    fi
    [ -f "$TARGET_DIR/mcp_server_main.py" ] || { fail "Kaynak dosyalar eksik: $TARGET_DIR"; return 1; }
    ok "Kaynak dosyalar hazır."

    # ------------------------------------------------------------------ 2
    step 2 "'uv' paket yöneticisi kontrol ediliyor"
    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
    local UV_EXE=""
    UV_EXE="$(command -v uv 2>/dev/null || true)"
    if [ -z "$UV_EXE" ]; then
        info "'uv' bulunamadı, resmi kaynaktan (astral.sh) kuruluyor..."
        if command -v curl >/dev/null 2>&1; then
            curl -LsSf https://astral.sh/uv/install.sh </dev/null | sh
        elif command -v wget >/dev/null 2>&1; then
            wget -qO- https://astral.sh/uv/install.sh </dev/null | sh
        else
            fail "'curl' veya 'wget' bulunamadı."
            return 1
        fi
        hash -r 2>/dev/null || true
        UV_EXE="$(command -v uv 2>/dev/null || true)"
        [ -z "$UV_EXE" ] && [ -x "$HOME/.local/bin/uv" ] && UV_EXE="$HOME/.local/bin/uv"
    fi
    [ -n "$UV_EXE" ] || { fail "'uv' kurulamadı. İnternet bağlantınızı kontrol edin."; return 1; }
    ok "$UV_EXE ($("$UV_EXE" --version))"

    # ------------------------------------------------------------------ 3
    step 3 "İzole Python 3.12 (yönetilen çalışma zamanı) hazırlanıyor"
    local MANAGED_PY=""
    MANAGED_PY="$("$UV_EXE" python find --managed-python 3.12 2>/dev/null || true)"
    if [ -z "$MANAGED_PY" ]; then
        "$UV_EXE" python install --managed-python 3.12 </dev/null || "$UV_EXE" python install 3.12 </dev/null || { fail "Python 3.12 kurulamadı."; return 1; }
        MANAGED_PY="$("$UV_EXE" python find --managed-python 3.12 2>/dev/null || true)"
    fi
    ok "Python 3.12 hazır${MANAGED_PY:+ ($MANAGED_PY)}."

    # ------------------------------------------------------------------ 4
    step 4 "Python kütüphaneleri kuruluyor (ilk kurulumda 1–3 dakika sürebilir)"
    local VENV_PYTHON="$TARGET_DIR/.venv/bin/python"
    if [ -d "$TARGET_DIR/.venv" ] && ! "$VENV_PYTHON" -c "import sys" >/dev/null 2>&1; then
        info "Bozuk sanal ortam temizleniyor..."
        rm -rf "$TARGET_DIR/.venv"
    fi
    ( cd "$TARGET_DIR" && "$UV_EXE" sync --managed-python --python 3.12 </dev/null ) \
        || ( cd "$TARGET_DIR" && "$UV_EXE" sync --python 3.12 </dev/null ) \
        || { fail "Python kütüphaneleri kurulamadı."; return 1; }
    [ -x "$VENV_PYTHON" ] || { fail "Sanal ortam oluşturulamadı ($VENV_PYTHON)."; return 1; }
    ok "Tüm kütüphaneler kuruldu."

    # ------------------------------------------------------------------ 5
    step 5 "Sunucu doğrulaması ve yapay zekâ asistanları yapılandırması"
    local HELPER_ARGS=("$TARGET_DIR/setup_helper.py" "--dir" "$TARGET_DIR" "--python" "$VENV_PYTHON")
    [ "$USE_GUI" = "1" ] && HELPER_ARGS+=("--gui")
    [ "$DRY_RUN" = "1" ] && HELPER_ARGS+=("--dry-run")
    [ "$SKIP_LIVE" = "1" ] && HELPER_ARGS+=("--skip-live-test")

    "$VENV_PYTHON" "${HELPER_ARGS[@]}" </dev/null
    local HELPER_RC=$?

    echo ""
    if [ "$HELPER_RC" = "0" ]; then
        printf "${GREEN}${BOLD}========================================================================${NC}\n"
        printf "${GREEN}${BOLD}  ✔ KURULUM BAŞARIYLA TAMAMLANDI — JurisAtlas Türkiye (tr-legal-mcp)${NC}\n"
        printf "${GREEN}${BOLD}========================================================================${NC}\n"
        echo "  Yapay zekâ uygulamanızı TAMAMEN kapatıp açın (macOS Claude: Cmd+Q)."
        echo "  Tek tıkla kaldırmak için: \"$VENV_PYTHON\" \"$TARGET_DIR/setup_helper.py\" --uninstall"
        return 0
    fi
    fail "Kurulum tamamlanamadı — yukarıdaki [HATA] satırlarına bakın."
    return 1
}

tr_legal_install "$@"
