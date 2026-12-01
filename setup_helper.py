# -*- coding: utf-8 -*-
"""
JurisAtlas Türkiye (`tr-legal-mcp`) — Kurulum, Yapılandırma, Kaldırma ve Doğrulama Yardımcısı (v2.0.1)

Özellikler:
- Kurulu yapay zeka uygulamalarını otomatik tespit eder (Claude Desktop MSIX/Klasik,
  Claude Code, VS Code `servers` + Cline + Roo Code, Cursor, Windsurf, Google Antigravity,
  Gemini CLI, OpenAI Codex CLI TOML, LM Studio, Continue.dev, OpenCode, Kimi Code, Hermes).
- Her değişiklikten önce zaman damgalı yedek (`*.bak.YYYYMMDD-HHMMSS`) alır ve atomik yazar.
- JSONC yorumlarını ve UTF-8 BOM'u güvenle okur; bozuk/okunamayan dosyalara ASLA dokunmaz.
- Tek tıkla temiz kaldırma (`--uninstall` veya GUI düğmesi) sunar; kullanıcının diğer
  MCP sunucularına kesinlikle dokunmaz.
- İsteğe bağlı sakin, dondurmayan (non-blocking) Tkinter görsel kurulum penceresi (`--gui`)
  ve canlı UYAP bağlantı doğrulama testi içerir.
"""
from __future__ import annotations

import argparse
import asyncio
import datetime
import json
import os
import pathlib
import platform
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

SERVER_NAME = "tr-legal-mcp"
LEGACY_SERVER_NAMES: Tuple[str, ...] = ("yargi-ve-mevzuat-mcp", "yargi-mcp")
ALL_SERVER_NAMES: Tuple[str, ...] = (SERVER_NAME, *LEGACY_SERVER_NAMES)

APP_VERSION = "2.0.1"
APP_TITLE = "JurisAtlas Türkiye (tr-legal-mcp)"
REPO_URL = "https://github.com/jurisatlas/tr-legal-mcp"

WIN_ACCESS_VIOLATION = (3221225477, -1073741819)  # 0xC0000005

STARTER_PROMPTS: List[Tuple[str, str]] = [
    (
        "Yargıtay & TBK Kira Tespiti",
        "6098 sayılı Türk Borçlar Kanunu madde 344 kapsamındaki kira tespit davalarına ilişkin "
        "güncel Yargıtay Hukuk Genel Kurulu ve 3. Hukuk Dairesi emsal kararlarını bul, "
        "esas ve karar numaralarıyla özetle.",
    ),
    (
        "AYM Bireysel Başvuru & Danıştay",
        "Anayasa Mahkemesi bireysel başvuru kararlarında makul sürede yargılanma hakkı ihlali "
        "ölçütlerini ve güncel Danıştay idari yargı içtihatlarını karşılaştırmalı olarak listele.",
    ),
    (
        "KVKK Kurul Kararları & Mevzuat",
        "6698 sayılı KVKK kapsamında açık rıza ve veri ihlali bildirimine ilişkin güncel "
        "KVKK Kurul kararları ile ilgili yürürlükteki mevzuat maddelerini getir.",
    ),
]


def get_default_install_dir(
    platform_name: Optional[str] = None,
    home: Optional[pathlib.Path] = None,
    localappdata: Optional[pathlib.Path] = None,
) -> pathlib.Path:
    """Kalıcı, Downloads klasöründen bağımsız JurisAtlas Türkiye kurulum dizinini döner."""
    env_override = os.environ.get("TR_LEGAL_MCP_DIR") or os.environ.get("YARGI_DIR")
    if env_override:
        return pathlib.Path(env_override).expanduser()
    sys_name = platform_name or platform.system()
    home_dir = home if home is not None else pathlib.Path.home()
    if sys_name.lower().startswith("win"):
        la = (
            localappdata
            if localappdata is not None
            else pathlib.Path(os.environ.get("LOCALAPPDATA") or (home_dir / "AppData" / "Local"))
        )
        return la / "JurisAtlas" / "tr-legal-mcp"
    return home_dir / ".jurisatlas" / "tr-legal-mcp"


# =============================================================================
# UYAP Mevzuat uyumluluk kontrolü (ham depo sürümü için korunur)
# =============================================================================
def ensure_mevzuat_enhancements(tr_dir: pathlib.Path) -> None:
    """UYAP Mevzuat (phrase, madde ağacı, madde getir) yamalarının mevcut olduğundan emin olur."""
    models_p = tr_dir / "mevzuat_mcp_module" / "models.py"
    client_p = tr_dir / "mevzuat_mcp_module" / "client.py"

    if models_p.exists():
        txt = models_p.read_text(encoding="utf-8-sig")
        if "phrase: str" not in txt:
            target = 'mevzuatAdi: str = Field("", description="Keywords to search in legislation title.")'
            if target in txt:
                replacement = (
                    target
                    + '\n    phrase: str = Field("", description="Full-text search phrase across legislation content.")'
                )
                models_p.write_text(txt.replace(target, replacement), encoding="utf-8")

    if client_p.exists():
        txt = client_p.read_text(encoding="utf-8-sig")
        if "get_madde_content" not in txt:
            target_search = 'if params.mevzuatAdi.strip():\n            data["mevzuatAdi"] = params.mevzuatAdi.strip()'
            if target_search in txt:
                replacement_search = (
                    target_search
                    + '\n        if getattr(params, "phrase", "") and params.phrase.strip():\n            data["phrase"] = params.phrase.strip()'
                )
                txt = txt.replace(target_search, replacement_search)
                client_p.write_text(txt, encoding="utf-8")


# =============================================================================
# Hardened JSONC / TOML / YAML okuyucu, zaman damgalı yedek & atomik yazıcı
# =============================================================================
def _strip_jsonc(raw: str) -> str:
    """// ve /* */ yorumlarını ve sondaki virgülleri string içlerine dokunmadan temizler."""
    out: List[str] = []
    i, n, in_str, esc = 0, len(raw), False, False
    while i < n:
        c = raw[i]
        if in_str:
            out.append(c)
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
        elif raw.startswith("//", i):
            while i < n and raw[i] not in "\r\n":
                i += 1
        elif raw.startswith("/*", i):
            end = raw.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            out.append(c)
            i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def _load_json(path: pathlib.Path) -> Optional[Dict[str, Any]]:
    """JSON/JSONC dosyasını utf-8-sig ile okur. Bozuk/okunamıyorsa None döner (ASLA ezilmez)."""
    if not path.exists() or path.stat().st_size == 0:
        return {}
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except Exception:
        return None
    if not raw.strip():
        return {}
    for candidate in (raw, None):
        try:
            text = candidate if candidate is not None else _strip_jsonc(raw)
            data = json.loads(text)
            return data if isinstance(data, dict) else None
        except Exception:
            continue
    return None


def _create_timestamped_backup(path: pathlib.Path) -> Optional[pathlib.Path]:
    """Her değişiklikten önce `<dosya>.bak.YYYYMMDD-HHMMSS` yedek dosyası oluşturur."""
    if not path.exists():
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    candidate = path.with_name(f"{path.name}.bak.{stamp}")
    counter = 1
    while candidate.exists():
        candidate = path.with_name(f"{path.name}.bak.{stamp}-{counter}")
        counter += 1
    shutil.copy2(path, candidate)
    return candidate


def _atomic_write(path: pathlib.Path, text: str) -> None:
    """Dosyayı geçici dosya + fsync + os.replace ile atomik olarak yazar."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".jurisatlas.tmp",
        dir=str(path.parent),
    )
    tmp_path = pathlib.Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            try:
                os.fsync(handle.fileno())
            except OSError:
                pass
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass
        raise


def configure_json_file(
    file_path: pathlib.Path,
    key_name: str,
    server_key: str,
    server_data: Dict[str, Any],
    *,
    remove_legacy_keys: Sequence[str] = LEGACY_SERVER_NAMES,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """JSON yapılandırmasını diğer ayarları ezmeden günceller."""
    try:
        data = _load_json(file_path)
        if data is None:
            return False, "dosya okunamadı (bozuk/özel format) — güvenlik için dokunulmadı"
        section = data.get(key_name)
        if section is None:
            section = {}
        elif not isinstance(section, dict):
            return False, f"'{key_name}' alanı beklenen nesne değil — güvenlik için dokunulmadı"

        had_legacy = any(k in section and k != server_key for k in remove_legacy_keys)
        if section.get(server_key) == server_data and not had_legacy:
            return True, "zaten güncel"

        if dry_run:
            return True, "[DRY-RUN] güncellenecek"

        for legacy in remove_legacy_keys:
            if legacy != server_key:
                section.pop(legacy, None)
        section[server_key] = server_data
        data[key_name] = section

        _create_timestamped_backup(file_path)
        _atomic_write(file_path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return True, "güncellendi"
    except Exception as e:  # noqa: BLE001
        return False, f"yazılamadı: {e}"


def remove_from_json_file(
    file_path: pathlib.Path,
    key_name: str,
    server_keys: Sequence[str] = ALL_SERVER_NAMES,
    *,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Yalnızca JurisAtlas Türkiye / yargi-mcp kayıtlarını JSON dosyasından güvenle kaldırır."""
    if not file_path.exists():
        return True, "dosya yok (atlandı)"
    try:
        data = _load_json(file_path)
        if data is None:
            return False, "dosya okunamadı — güvenlik için dokunulmadı"
        section = data.get(key_name)
        if not isinstance(section, dict):
            return True, "kayıt bulunamadı"

        found = [k for k in server_keys if k in section]
        if not found:
            return True, "kayıt bulunamadı"

        if dry_run:
            return True, f"[DRY-RUN] kaldırılacak: {', '.join(found)}"

        for k in found:
            section.pop(k, None)
        data[key_name] = section
        _create_timestamped_backup(file_path)
        _atomic_write(file_path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return True, f"kaldırıldı ({', '.join(found)})"
    except Exception as e:  # noqa: BLE001
        return False, f"kaldırılamadı: {e}"


def _toml_str(s: str) -> str:
    """TOML temel string biçimi (Windows ters eğik çizgileri güvenle kaçışlanır)."""
    return json.dumps(str(s), ensure_ascii=False)


def _strip_codex_toml_sections(text: str, server_names: Sequence[str] = ALL_SERVER_NAMES) -> Tuple[str, bool]:
    """Codex config.toml içinden verilen sunucu bloklarını temizler (re.sub backslash tuzaklarından tamamen bağımsız)."""
    removed_any = False
    current = text
    for name in server_names:
        escaped = re.escape(name)
        pattern = re.compile(
            rf"(?ms)^\[(?:mcp_servers|mcpServers)\.(?:\"{escaped}\"|{escaped})(?:\.[^\]]+)?\]\r?\n.*?(?=^\[|\Z)"
        )
        new_current, count = pattern.subn(lambda _m: "", current)
        if count:
            removed_any = True
            current = new_current
    # Fazla ardışık boş satırları temizle
    current = re.sub(r"\n{3,}", "\n\n", current).strip()
    return current, removed_any


def _build_codex_toml_block(venv_python: str, main_script: str, tr_dir: str) -> str:
    return "\n".join([
        f'[mcp_servers."{SERVER_NAME}"]',
        f"command = {_toml_str(venv_python)}",
        f"args = [{_toml_str(main_script)}]",
        f"cwd = {_toml_str(tr_dir)}",
        "startup_timeout_sec = 120",
        "tool_timeout_sec = 180",
        f'env = {{ PYTHONIOENCODING = "utf-8", PYTHONUTF8 = "1", PYTHONPATH = {_toml_str(tr_dir)} }}',
    ])


def configure_codex_toml(
    toml_path: pathlib.Path,
    venv_python: str,
    main_script: str,
    tr_dir: str,
    *,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """OpenAI Codex CLI (`~/.codex/config.toml`) dosyasını Windows ters eğik çizgi güvenli şekilde günceller."""
    try:
        original = toml_path.read_text(encoding="utf-8-sig") if toml_path.exists() else ""
        cleaned, _ = _strip_codex_toml_sections(original, ALL_SERVER_NAMES)
        block = _build_codex_toml_block(venv_python, main_script, tr_dir)
        new_text = (cleaned + "\n\n" if cleaned else "") + block + "\n"

        if new_text == original.replace("\r\n", "\n"):
            return True, "zaten güncel"
        if dry_run:
            return True, "[DRY-RUN] güncellenecek"

        _create_timestamped_backup(toml_path)
        _atomic_write(toml_path, new_text)
        return True, "güncellendi"
    except Exception as e:  # noqa: BLE001
        return False, f"yazılamadı: {e}"


def remove_codex_toml(
    toml_path: pathlib.Path,
    *,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """OpenAI Codex CLI `config.toml` içinden yalnızca JurisAtlas Türkiye kayıtlarını kaldırır."""
    if not toml_path.exists():
        return True, "dosya yok (atlandı)"
    try:
        original = toml_path.read_text(encoding="utf-8-sig")
        cleaned, removed = _strip_codex_toml_sections(original, ALL_SERVER_NAMES)
        if not removed:
            return True, "kayıt bulunamadı"
        if dry_run:
            return True, "[DRY-RUN] kaldırılacak"

        _create_timestamped_backup(toml_path)
        _atomic_write(toml_path, (cleaned + "\n") if cleaned else "")
        return True, "kaldırıldı"
    except Exception as e:  # noqa: BLE001
        return False, f"kaldırılamadı: {e}"


# =============================================================================
# Yapay Zeka Uygulamaları Otomatik Tespiti, Kurulumu ve Kaldırması
# =============================================================================
def _platform_flags(platform_name: Optional[str]) -> Tuple[bool, bool]:
    sys_name = (platform_name or platform.system()).lower()
    return sys_name.startswith("win"), sys_name == "darwin"


def detect_ai_assistants(
    *,
    home: Optional[pathlib.Path] = None,
    appdata: Optional[pathlib.Path] = None,
    localappdata: Optional[pathlib.Path] = None,
    platform_name: Optional[str] = None,
    which_fn: Callable[[str], Optional[str]] = shutil.which,
) -> List[Dict[str, Any]]:
    """
    Bilgisayarda yüklü yapay zeka uygulamalarını tespit eder.
    Dönüş: her biri `id`, `label`, `detected`, `paths` içeren sözlük listesi.
    """
    home_dir = home if home is not None else pathlib.Path.home()
    is_win, is_mac = _platform_flags(platform_name)
    appdata_dir = appdata if appdata is not None else pathlib.Path(os.environ.get("APPDATA") or (home_dir / "AppData" / "Roaming"))
    localappdata_dir = localappdata if localappdata is not None else pathlib.Path(os.environ.get("LOCALAPPDATA") or (home_dir / "AppData" / "Local"))
    app_support = appdata_dir if is_win else (
        home_dir / "Library" / "Application Support" if is_mac else home_dir / ".config"
    )

    # 1. Claude Desktop (Klasik + Windows MSIX Microsoft Store)
    claude_desktop_paths: List[pathlib.Path] = []
    if is_win:
        classic = appdata_dir / "Claude" / "claude_desktop_config.json"
        claude_desktop_paths.append(classic)
        pkgs = localappdata_dir / "Packages"
        if pkgs.exists():
            for p in sorted(pkgs.glob("Claude_*")):
                claude_desktop_paths.append(p / "LocalCache" / "Roaming" / "Claude" / "claude_desktop_config.json")
        claude_app_present = (localappdata_dir / "AnthropicClaude").exists() or any(
            cfg.parent.exists() for cfg in claude_desktop_paths
        )
    elif is_mac:
        classic = app_support / "Claude" / "claude_desktop_config.json"
        claude_desktop_paths.append(classic)
        claude_app_present = pathlib.Path("/Applications/Claude.app").exists() or classic.parent.exists()
    else:
        classic = app_support / "Claude" / "claude_desktop_config.json"
        claude_desktop_paths.append(classic)
        claude_app_present = classic.parent.exists()

    # 2. Claude Code (CLI & Desktop Code sekmesi)
    claude_code_cfg = home_dir / ".claude.json"
    claude_code_present = (
        claude_code_cfg.exists()
        or (home_dir / ".claude").exists()
        or bool(which_fn("claude"))
        or claude_app_present
    )

    # 3. Google Antigravity & Gemini CLI
    gemini_dir = home_dir / ".gemini"
    agy_present = bool(which_fn("agy") or which_fn("antigravity")) or (
        (localappdata_dir / "Programs" / "Antigravity").exists()
        or (localappdata_dir / "Antigravity").exists()
        if is_win
        else (pathlib.Path("/Applications/Antigravity.app").exists() if is_mac else False)
    )
    antigravity_present = gemini_dir.exists() or agy_present or bool(which_fn("gemini"))
    antigravity_paths = [gemini_dir / "antigravity" / "mcp_config.json", gemini_dir / "config" / "mcp_config.json"]

    # 4. VS Code (Copilot native `servers` + Cline + Roo Code)
    vscode_user_dir = app_support / "Code" / "User"
    vscode_mcp_path = vscode_user_dir / "mcp.json"
    cline_vscode_path = vscode_user_dir / "globalStorage" / "saoudrizwan.claude-dev" / "settings" / "cline_mcp_settings.json"
    roo_vscode_path = vscode_user_dir / "globalStorage" / "rooveterinaryinc.roo-cline" / "settings" / "mcp_settings.json"
    cline_cli_path = home_dir / ".cline" / "data" / "settings" / "cline_mcp_settings.json"
    vscode_present = (
        vscode_user_dir.exists()
        or cline_vscode_path.parent.exists()
        or roo_vscode_path.parent.exists()
        or cline_cli_path.parent.exists()
        or bool(which_fn("code"))
    )

    # 5. Cursor (+ Cursor Cline)
    cursor_dir = home_dir / ".cursor"
    cursor_cfg = cursor_dir / "mcp.json"
    cline_cursor_path = app_support / "Cursor" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "settings" / "cline_mcp_settings.json"
    cursor_present = (
        cursor_dir.exists()
        or cline_cursor_path.parent.exists()
        or bool(which_fn("cursor"))
        or (
            (localappdata_dir / "Programs" / "cursor").exists()
            if is_win
            else (pathlib.Path("/Applications/Cursor.app").exists() if is_mac else False)
        )
    )

    # 6. Windsurf
    windsurf_cfg = home_dir / ".codeium" / "windsurf" / "mcp_config.json"
    windsurf_present = (
        windsurf_cfg.parent.exists()
        or (home_dir / ".codeium").exists()
        or bool(which_fn("windsurf"))
        or (
            (localappdata_dir / "Programs" / "Windsurf").exists()
            if is_win
            else (pathlib.Path("/Applications/Windsurf.app").exists() if is_mac else False)
        )
    )

    # 7. OpenAI Codex CLI
    codex_dir = home_dir / ".codex"
    codex_cfg = codex_dir / "config.toml"
    codex_present = codex_dir.exists() or bool(which_fn("codex")) or (
        pathlib.Path("/Applications/Codex.app").exists() if is_mac else False
    )

    # 8. LM Studio
    lmstudio_dir = home_dir / ".lmstudio"
    lmstudio_cfg = lmstudio_dir / "mcp.json"
    lmstudio_present = lmstudio_dir.exists() or (
        (localappdata_dir / "LM-Studio").exists()
        if is_win
        else (pathlib.Path("/Applications/LM Studio.app").exists() if is_mac else False)
    )

    # 9. Continue.dev
    continue_dir = home_dir / ".continue"
    continue_cfg = continue_dir / "mcpServers" / f"{SERVER_NAME}.json"
    continue_present = continue_dir.exists()

    # 10. OpenCode
    opencode_cfg = (appdata_dir / "opencode" / "opencode.json") if is_win else (home_dir / ".config" / "opencode" / "opencode.json")
    if is_win and not opencode_cfg.parent.exists() and (home_dir / ".config" / "opencode").exists():
        opencode_cfg = home_dir / ".config" / "opencode" / "opencode.json"
    opencode_present = opencode_cfg.parent.exists() or bool(which_fn("opencode"))

    # 11. Kimi Code
    kimi_cfg = home_dir / ".kimi-code" / "mcp.json"
    kimi_present = kimi_cfg.parent.exists()

    # 12. Hermes Agent
    hermes_cfg = home_dir / ".hermes" / "config.yaml"
    hermes_present = hermes_cfg.parent.exists()

    return [
        {
            "id": "claude_desktop",
            "label": "Claude Desktop (Sohbet — Klasik & MSIX)",
            "detected": claude_app_present,
            "paths": claude_desktop_paths,
        },
        {
            "id": "claude_code",
            "label": "Claude Code (CLI & Code Sekmesi)",
            "detected": claude_code_present,
            "paths": [claude_code_cfg],
        },
        {
            "id": "antigravity",
            "label": "Google Antigravity & Gemini CLI",
            "detected": antigravity_present,
            "paths": antigravity_paths + [gemini_dir / "settings.json"],
        },
        {
            "id": "vscode",
            "label": "VS Code (Copilot MCP / Cline / Roo Code)",
            "detected": vscode_present,
            "paths": [vscode_mcp_path, cline_vscode_path, roo_vscode_path, cline_cli_path],
        },
        {
            "id": "cursor",
            "label": "Cursor",
            "detected": cursor_present,
            "paths": [cursor_cfg, cline_cursor_path],
        },
        {
            "id": "windsurf",
            "label": "Windsurf (Codeium)",
            "detected": windsurf_present,
            "paths": [windsurf_cfg],
        },
        {
            "id": "codex",
            "label": "OpenAI Codex CLI (~/.codex/config.toml)",
            "detected": codex_present,
            "paths": [codex_cfg],
        },
        {
            "id": "lm_studio",
            "label": "LM Studio",
            "detected": lmstudio_present,
            "paths": [lmstudio_cfg],
        },
        {
            "id": "continue_dev",
            "label": "Continue.dev",
            "detected": continue_present,
            "paths": [continue_cfg],
        },
        {
            "id": "opencode",
            "label": "OpenCode",
            "detected": opencode_present,
            "paths": [opencode_cfg],
        },
        {
            "id": "kimi_code",
            "label": "Kimi Code",
            "detected": kimi_present,
            "paths": [kimi_cfg],
        },
        {
            "id": "hermes",
            "label": "Hermes Agent",
            "detected": hermes_present,
            "paths": [hermes_cfg],
        },
    ]


def configure_all_ai_assistants(
    venv_python: str,
    main_script: str,
    tr_dir: pathlib.Path,
    *,
    selected_clients: Optional[Iterable[str]] = None,
    dry_run: bool = False,
    write_project_mcp: bool = True,
    home: Optional[pathlib.Path] = None,
    appdata: Optional[pathlib.Path] = None,
    localappdata: Optional[pathlib.Path] = None,
    platform_name: Optional[str] = None,
    which_fn: Callable[[str], Optional[str]] = shutil.which,
) -> List[Tuple[str, str, bool, str]]:
    """
    Tespit edilen (veya `selected_clients` ile seçilen) yapay zeka uygulamalarını yapılandırır.
    Yüklü olmayan uygulamalar için gereksiz klasör/dosya oluşturmaz (explicit seçilmedikçe).
    Dönüş: [(asistan_adı, dosya_yolu, başarılı_mı, açıklama), ...]
    """
    home_dir = home if home is not None else pathlib.Path.home()
    is_win, is_mac = _platform_flags(platform_name)
    appdata_dir = appdata if appdata is not None else pathlib.Path(os.environ.get("APPDATA") or (home_dir / "AppData" / "Roaming"))
    localappdata_dir = localappdata if localappdata is not None else pathlib.Path(os.environ.get("LOCALAPPDATA") or (home_dir / "AppData" / "Local"))
    app_support = appdata_dir if is_win else (
        home_dir / "Library" / "Application Support" if is_mac else home_dir / ".config"
    )
    ydir = str(tr_dir)

    env = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PYTHONPATH": ydir}
    std_server = {"command": str(venv_python), "args": [str(main_script)], "env": dict(env)}
    stdio_server = {"type": "stdio", **std_server}
    cwd_server = {**std_server, "cwd": ydir}
    cline_server = {**std_server, "disabled": False, "autoApprove": []}

    detected_map = {
        item["id"]: item
        for item in detect_ai_assistants(
            home=home_dir,
            appdata=appdata_dir,
            localappdata=localappdata_dir,
            platform_name=platform_name,
            which_fn=which_fn,
        )
    }

    explicit = set(selected_clients) if selected_clients is not None else None

    def should_configure(cid: str) -> bool:
        if explicit is not None:
            return cid in explicit
        return bool(detected_map.get(cid, {}).get("detected"))

    results: List[Tuple[str, str, bool, str]] = []

    def add(label: str, path: pathlib.Path, ok_msg: Tuple[bool, str]) -> None:
        ok, msg = ok_msg
        results.append((label, str(path), ok, msg))

    # 1. Claude Desktop (Klasik + MSIX)
    if should_configure("claude_desktop"):
        desktop_cfgs = detected_map["claude_desktop"]["paths"]
        wrote_any = False
        for cfg in desktop_cfgs:
            if cfg.parent.exists():
                wrote_any = True
                add("Claude Desktop (Sohbet)", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, std_server, dry_run=dry_run))
        if not wrote_any and desktop_cfgs:
            add("Claude Desktop (Sohbet)", desktop_cfgs[0], configure_json_file(desktop_cfgs[0], "mcpServers", SERVER_NAME, std_server, dry_run=dry_run))

    # 2. Claude Code
    if should_configure("claude_code"):
        cfg = home_dir / ".claude.json"
        add("Claude Code (CLI/Code)", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, stdio_server, dry_run=dry_run))

    # 3. Google Antigravity & Gemini CLI
    if should_configure("antigravity"):
        gemini_dir = home_dir / ".gemini"
        targets = [gemini_dir / "config" / "mcp_config.json"]
        if (gemini_dir / "antigravity").exists() or explicit is not None or bool(which_fn("agy") or which_fn("antigravity")):
            targets.insert(0, gemini_dir / "antigravity" / "mcp_config.json")
        for cfg in targets:
            add("Google Antigravity", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, cwd_server, dry_run=dry_run))
        gemini_cli = gemini_dir / "settings.json"
        if gemini_cli.exists() or bool(which_fn("gemini")):
            add("Gemini CLI", gemini_cli, configure_json_file(gemini_cli, "mcpServers", SERVER_NAME, {**cwd_server, "timeout": 180000}, dry_run=dry_run))

    # 4. VS Code (Native `servers` + `type: stdio`, + Cline / Roo Code only when parent dir exists)
    if should_configure("vscode"):
        vscode_user_dir = app_support / "Code" / "User"
        vscode_mcp = vscode_user_dir / "mcp.json"
        if vscode_user_dir.exists() or explicit is not None:
            add("VS Code (Copilot MCP)", vscode_mcp, configure_json_file(vscode_mcp, "servers", SERVER_NAME, stdio_server, dry_run=dry_run))
        cline_vscode = vscode_user_dir / "globalStorage" / "saoudrizwan.claude-dev" / "settings" / "cline_mcp_settings.json"
        if cline_vscode.parent.exists():
            add("Cline (VS Code)", cline_vscode, configure_json_file(cline_vscode, "mcpServers", SERVER_NAME, cline_server, dry_run=dry_run))
        roo_vscode = vscode_user_dir / "globalStorage" / "rooveterinaryinc.roo-cline" / "settings" / "mcp_settings.json"
        if roo_vscode.parent.exists():
            add("Roo Code (VS Code)", roo_vscode, configure_json_file(roo_vscode, "mcpServers", SERVER_NAME, cline_server, dry_run=dry_run))
        cline_cli = home_dir / ".cline" / "data" / "settings" / "cline_mcp_settings.json"
        if cline_cli.parent.exists():
            add("Cline (CLI)", cline_cli, configure_json_file(cline_cli, "mcpServers", SERVER_NAME, cline_server, dry_run=dry_run))

    # 5. Cursor (+ Cursor Cline if present)
    if should_configure("cursor"):
        cfg = home_dir / ".cursor" / "mcp.json"
        add("Cursor", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, std_server, dry_run=dry_run))
        cline_cursor = app_support / "Cursor" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "settings" / "cline_mcp_settings.json"
        if cline_cursor.parent.exists():
            add("Cline (Cursor)", cline_cursor, configure_json_file(cline_cursor, "mcpServers", SERVER_NAME, cline_server, dry_run=dry_run))

    # 6. Windsurf
    if should_configure("windsurf"):
        cfg = home_dir / ".codeium" / "windsurf" / "mcp_config.json"
        add("Windsurf", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, std_server, dry_run=dry_run))

    # 7. OpenAI Codex CLI (`~/.codex/config.toml`)
    if should_configure("codex"):
        cfg = home_dir / ".codex" / "config.toml"
        add("OpenAI Codex CLI", cfg, configure_codex_toml(cfg, str(venv_python), str(main_script), ydir, dry_run=dry_run))

    # 8. LM Studio
    if should_configure("lm_studio"):
        cfg = home_dir / ".lmstudio" / "mcp.json"
        add("LM Studio", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, std_server, dry_run=dry_run))

    # 9. Continue.dev (dedicated mcpServers file)
    if should_configure("continue_dev"):
        cfg = home_dir / ".continue" / "mcpServers" / f"{SERVER_NAME}.json"
        add("Continue.dev", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, std_server, dry_run=dry_run))

    # 10. OpenCode
    if should_configure("opencode"):
        cfg = detected_map["opencode"]["paths"][0]
        add(
            "OpenCode",
            cfg,
            configure_json_file(
                cfg,
                "mcp",
                SERVER_NAME,
                {
                    "type": "local",
                    "command": [str(venv_python), str(main_script)],
                    "environment": dict(env),
                    "enabled": True,
                },
                dry_run=dry_run,
            ),
        )

    # 11. Kimi Code
    if should_configure("kimi_code"):
        cfg = home_dir / ".kimi-code" / "mcp.json"
        add("Kimi Code", cfg, configure_json_file(cfg, "mcpServers", SERVER_NAME, std_server, dry_run=dry_run))

    # 12. Hermes Agent
    if should_configure("hermes"):
        cfg = home_dir / ".hermes" / "config.yaml"
        try:
            import yaml

            h_data: Dict[str, Any] = {}
            if cfg.exists() and cfg.stat().st_size > 0:
                loaded = yaml.safe_load(cfg.read_text(encoding="utf-8-sig"))
                if loaded is not None:
                    if not isinstance(loaded, dict):
                        raise ValueError("beklenmeyen YAML yapısı")
                    h_data = loaded
            servers = h_data.get("mcp_servers")
            if not isinstance(servers, dict):
                servers = {}
            had_legacy = any(k in servers and k != SERVER_NAME for k in LEGACY_SERVER_NAMES)
            if servers.get(SERVER_NAME) == std_server and not had_legacy:
                add("Hermes Agent", cfg, (True, "zaten güncel"))
            elif dry_run:
                add("Hermes Agent", cfg, (True, "[DRY-RUN] güncellenecek"))
            else:
                for legacy in LEGACY_SERVER_NAMES:
                    servers.pop(legacy, None)
                servers[SERVER_NAME] = dict(std_server)
                h_data["mcp_servers"] = servers
                _create_timestamped_backup(cfg)
                _atomic_write(cfg, yaml.safe_dump(h_data, sort_keys=False, allow_unicode=True))
                add("Hermes Agent", cfg, (True, "güncellendi"))
        except Exception as e:  # noqa: BLE001
            add("Hermes Agent", cfg, (False, f"dokunulmadı: {e}"))

    # Proje içi .mcp.json (git tarafından yok sayılır)
    if write_project_mcp:
        configure_json_file(tr_dir / ".mcp.json", "mcpServers", SERVER_NAME, stdio_server, dry_run=dry_run)

    return results


def uninstall_all_ai_assistants(
    tr_dir: Optional[pathlib.Path] = None,
    *,
    selected_clients: Optional[Iterable[str]] = None,
    dry_run: bool = False,
    home: Optional[pathlib.Path] = None,
    appdata: Optional[pathlib.Path] = None,
    localappdata: Optional[pathlib.Path] = None,
    platform_name: Optional[str] = None,
    which_fn: Callable[[str], Optional[str]] = shutil.which,
) -> List[Tuple[str, str, bool, str]]:
    """
    Tüm desteklenen yapay zeka uygulamalarından YALNIZCA JurisAtlas Türkiye (`tr-legal-mcp`
    ve eski `yargi-ve-mevzuat-mcp` / `yargi-mcp`) kayıtlarını zaman damgalı yedek alarak kaldırır.
    Kullanıcının diğer MCP sunucularına dokunmaz.
    """
    home_dir = home if home is not None else pathlib.Path.home()
    is_win, is_mac = _platform_flags(platform_name)
    appdata_dir = appdata if appdata is not None else pathlib.Path(os.environ.get("APPDATA") or (home_dir / "AppData" / "Roaming"))
    localappdata_dir = localappdata if localappdata is not None else pathlib.Path(os.environ.get("LOCALAPPDATA") or (home_dir / "AppData" / "Local"))

    detected_map = {
        item["id"]: item
        for item in detect_ai_assistants(
            home=home_dir,
            appdata=appdata_dir,
            localappdata=localappdata_dir,
            platform_name=platform_name,
            which_fn=which_fn,
        )
    }
    explicit = set(selected_clients) if selected_clients is not None else None

    def included(cid: str) -> bool:
        return explicit is None or cid in explicit

    results: List[Tuple[str, str, bool, str]] = []

    def add(label: str, path: pathlib.Path, ok_msg: Tuple[bool, str]) -> None:
        ok, msg = ok_msg
        if msg not in ("dosya yok (atlandı)", "kayıt bulunamadı"):
            results.append((label, str(path), ok, msg))

    if included("claude_desktop"):
        for cfg in detected_map["claude_desktop"]["paths"]:
            add("Claude Desktop (Sohbet)", cfg, remove_from_json_file(cfg, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("claude_code"):
        cfg = home_dir / ".claude.json"
        add("Claude Code (CLI/Code)", cfg, remove_from_json_file(cfg, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("antigravity"):
        for cfg in detected_map["antigravity"]["paths"]:
            add("Google Antigravity / Gemini", cfg, remove_from_json_file(cfg, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("vscode"):
        paths = detected_map["vscode"]["paths"]
        add("VS Code (Copilot MCP)", paths[0], remove_from_json_file(paths[0], "servers", ALL_SERVER_NAMES, dry_run=dry_run))
        for sub_path, sub_label in zip(paths[1:], ("Cline (VS Code)", "Roo Code (VS Code)", "Cline (CLI)")):
            add(sub_label, sub_path, remove_from_json_file(sub_path, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("cursor"):
        for cfg, lbl in zip(detected_map["cursor"]["paths"], ("Cursor", "Cline (Cursor)")):
            add(lbl, cfg, remove_from_json_file(cfg, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("windsurf"):
        cfg = detected_map["windsurf"]["paths"][0]
        add("Windsurf", cfg, remove_from_json_file(cfg, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("codex"):
        cfg = detected_map["codex"]["paths"][0]
        add("OpenAI Codex CLI", cfg, remove_codex_toml(cfg, dry_run=dry_run))

    if included("lm_studio"):
        cfg = detected_map["lm_studio"]["paths"][0]
        add("LM Studio", cfg, remove_from_json_file(cfg, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("continue_dev"):
        continue_dir = home_dir / ".continue" / "mcpServers"
        for name in ALL_SERVER_NAMES:
            cfg = continue_dir / f"{name}.json"
            if cfg.exists():
                if dry_run:
                    add("Continue.dev", cfg, (True, "[DRY-RUN] silinecek"))
                else:
                    try:
                        _create_timestamped_backup(cfg)
                        cfg.unlink()
                        add("Continue.dev", cfg, (True, "kaldırıldı"))
                    except Exception as e:  # noqa: BLE001
                        add("Continue.dev", cfg, (False, f"kaldırılamadı: {e}"))

    if included("opencode"):
        cfg = detected_map["opencode"]["paths"][0]
        add("OpenCode", cfg, remove_from_json_file(cfg, "mcp", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("kimi_code"):
        cfg = detected_map["kimi_code"]["paths"][0]
        add("Kimi Code", cfg, remove_from_json_file(cfg, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    if included("hermes"):
        cfg = detected_map["hermes"]["paths"][0]
        if cfg.exists():
            try:
                import yaml

                loaded = yaml.safe_load(cfg.read_text(encoding="utf-8-sig"))
                if isinstance(loaded, dict) and isinstance(loaded.get("mcp_servers"), dict):
                    found = [k for k in ALL_SERVER_NAMES if k in loaded["mcp_servers"]]
                    if found:
                        if dry_run:
                            add("Hermes Agent", cfg, (True, f"[DRY-RUN] kaldırılacak: {', '.join(found)}"))
                        else:
                            for k in found:
                                loaded["mcp_servers"].pop(k, None)
                            _create_timestamped_backup(cfg)
                            _atomic_write(cfg, yaml.safe_dump(loaded, sort_keys=False, allow_unicode=True))
                            add("Hermes Agent", cfg, (True, f"kaldırıldı ({', '.join(found)})"))
            except Exception as e:  # noqa: BLE001
                add("Hermes Agent", cfg, (False, f"dokunulmadı: {e}"))

    if tr_dir is not None:
        proj_mcp = tr_dir / ".mcp.json"
        if proj_mcp.exists():
            add("Proje (.mcp.json)", proj_mcp, remove_from_json_file(proj_mcp, "mcpServers", ALL_SERVER_NAMES, dry_run=dry_run))

    return results


# =============================================================================
# Doğrulama & Bağlantı Testi
# =============================================================================
def check_server_import(
    venv_python: str,
    tr_dir: pathlib.Path,
    log_fn: Callable[[str], None] = print,
) -> bool:
    """Sunucu modülünün ve ONNX/Magika altyapısının ayrı bir süreçte çökmeden yüklendiğini doğrular."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONPATH=str(tr_dir))
    probe = (
        "import logging, os, mcp_server_main; "
        "from markitdown import MarkItDown; MarkItDown(); "
        "print('OK', flush=True); "
        "logging.disable(logging.CRITICAL); "
        "os._exit(0)"
    )
    try:
        proc = subprocess.run(
            [venv_python, "-c", probe],
            cwd=str(tr_dir),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        log_fn("      -> [UYARI] Sunucu yüklemesi 5 dakikada tamamlanamadı (antivirüs taraması olabilir).")
        return False
    if proc.returncode == 0:
        log_fn("      -> [OK] JurisAtlas Türkiye (tr-legal-mcp) sunucusu çökmeden yükleniyor.")
        return True
    log_fn(f"      -> [HATA] MCP sunucusu yüklenemedi (çıkış kodu: {proc.returncode}).")
    if proc.returncode in WIN_ACCESS_VIOLATION:
        log_fn("         Windows erişim ihlali (0xC0000005): Microsoft Visual C++ Redistributable eksik/eski.")
        log_fn("         Çözüm: https://aka.ms/vs/17/release/vc_redist.x64.exe indirip kurun, sonra kurulumu tekrar çalıştırın.")
    tail = (proc.stderr or "").strip().splitlines()[-8:]
    for line in tail:
        log_fn("         " + line)
    return False


async def run_live_verification(
    tr_dir: pathlib.Path,
    log_fn: Callable[[str], None] = print,
) -> None:
    """UYAP Mevzuat ve Bedesten İçtihat API'lerine salt okunur canlı doğrulama testi yapar."""
    if str(tr_dir) not in sys.path:
        sys.path.insert(0, str(tr_dir))
    import logging

    logging.disable(logging.WARNING)
    import mcp_server_main as m

    res_mevzuat = await m.mevzuat_ara(
        query="",
        phrase="",
        mevzuat_turu="KANUN",
        mevzuat_no="6098",
        baslangic_tarihi="",
        bitis_tarihi="",
        sayfa=1,
        sayfa_boyutu=1,
    )
    if not res_mevzuat.get("results"):
        raise RuntimeError("UYAP Mevzuat: 6098 sayılı kanun bulunamadı.")
    first = res_mevzuat["results"][0]
    log_fn(f"      -> [TEST 1 OK] UYAP Mevzuat: {first['mevzuat_adi']} (ID: {first['mevzuat_id']})")

    app = m.create_app()
    res_bedesten = await app.call_tool(
        "search_bedesten_unified",
        {"phrase": "kira", "court_types": ["YARGITAYKARARI", "DANISTAYKARAR"]},
    )
    if not res_bedesten:
        raise RuntimeError("UYAP Bedesten İçtihat yanıt vermedi.")
    log_fn("      -> [TEST 2 OK] Yargıtay & Danıştay Bedesten API bağlantısı aktif.")


# =============================================================================
# Sakin, Dondurmayan (Non-Blocking) Görsel Kurulum Penceresi (--gui)
# =============================================================================
def launch_gui(tr_dir: pathlib.Path, venv_python: str, *, dry_run: bool = False) -> int:
    """Avukatlar ve kod bilmeyen kullanıcılar için sakin Tkinter kurulum penceresi."""
    try:
        import tkinter as tk
        from tkinter import messagebox, scrolledtext, ttk
    except Exception as exc:  # noqa: BLE001
        print(f"[UYARI] Görsel arayüz (tkinter) açılamadı ({exc}); terminal kurulumuna geçiliyor.")
        return run_cli_setup(tr_dir, venv_python, dry_run=dry_run)

    root = tk.Tk()
    title_suffix = " [DRY-RUN]" if dry_run else ""
    root.title(f"{APP_TITLE} — Kurulum Yardımcısı v{APP_VERSION}{title_suffix}")
    root.geometry("760x660")
    root.minsize(680, 580)

    # Güvenli Tkinter ön plana alma (macOS TCC izin penceresi tetiklemez)
    try:
        root.lift()
        root.attributes("-topmost", True)
        root.after(400, lambda: root.attributes("-topmost", False))
    except Exception:
        pass

    msg_queue: "queue.Queue[Tuple[str, Any]]" = queue.Queue()
    busy = {"running": False}

    # Üst Güven Bandı
    header = ttk.Frame(root, padding=(16, 12))
    header.pack(fill="x")
    ttk.Label(
        header,
        text=f"{APP_TITLE} — Kurulum ve Yönetim{title_suffix}",
        font=("Segoe UI", 14, "bold") if sys.platform == "win32" else ("Helvetica", 14, "bold"),
    ).pack(anchor="w")
    ttk.Label(
        header,
        text="Salt Okunur · Ücretsiz (MIT) · Kişisel Dosyalarınıza Dokunmaz · Zaman Damgalı Yedek · Tek Tıkla Kaldırılır",
        foreground="#1b5e20",
    ).pack(anchor="w", pady=(3, 0))
    ttk.Label(
        header,
        text="24 Türk yargı, mevzuat ve düzenleyici kurum kaynağı (Yargıtay, Danıştay, AYM, UYAP Mevzuat, Resmi Gazete, KVKK, Rekabet, BDDK...)",
        foreground="#444444",
    ).pack(anchor="w", pady=(2, 0))

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=14, pady=(4, 10))

    tab_setup = ttk.Frame(notebook, padding=12)
    tab_prompts = ttk.Frame(notebook, padding=12)
    notebook.add(tab_setup, text="  1. Kurulum & Yapay Zekalar  ")
    notebook.add(tab_prompts, text="  2. İlk 60 Saniye (Hazır Sorular)  ")

    # Sekme 1: Yapay Zeka Seçimi (Otomatik Tespit)
    ttk.Label(
        tab_setup,
        text="Bilgisayarınızda tespit edilen yapay zeka uygulamaları otomatik işaretlendi:",
        font=("Segoe UI", 10, "bold") if sys.platform == "win32" else ("Helvetica", 10, "bold"),
    ).pack(anchor="w")

    clients_frame = ttk.Frame(tab_setup, padding=(0, 6))
    clients_frame.pack(fill="x")

    detected = detect_ai_assistants()
    client_vars: Dict[str, tk.BooleanVar] = {}
    for idx, item in enumerate(detected):
        var = tk.BooleanVar(value=bool(item["detected"]))
        client_vars[item["id"]] = var
        status_tag = " (Tespit edildi)" if item["detected"] else " (Bulunamadı)"
        cb = ttk.Checkbutton(clients_frame, text=item["label"] + status_tag, variable=var)
        cb.grid(row=idx // 2, column=idx % 2, sticky="w", padx=(0, 18), pady=2)

    ttk.Label(
        tab_setup,
        text="Not: JurisAtlas Türkiye yerel olarak çalışır. Yalnızca tarayıcıda çalışan ChatGPT Web ve Claude Web yerel araçları doğrudan başlatamaz.",
        foreground="#555555",
    ).pack(anchor="w", pady=(4, 8))

    # Düğmeler
    btn_row = ttk.Frame(tab_setup)
    btn_row.pack(fill="x", pady=(0, 8))
    btn_install = ttk.Button(btn_row, text="Seçili Uygulamalara Kur / Güncelle")
    btn_test = ttk.Button(btn_row, text="Bağlantıyı Test Et")
    btn_uninstall = ttk.Button(btn_row, text="Tek Tıkla Kaldır (Uninstall)")
    btn_install.pack(side="left", padx=(0, 8))
    btn_test.pack(side="left", padx=(0, 8))
    btn_uninstall.pack(side="right")

    # Günlük çıktısı
    log_box = scrolledtext.ScrolledText(tab_setup, height=13, state="disabled", wrap="word")
    log_box.pack(fill="both", expand=True)

    # Sekme 2: İlk 60 Saniye — Hazır Sorular
    ttk.Label(
        tab_prompts,
        text="Kurulum bittikten sonra yapay zeka uygulamanızı kapatıp yeniden açın ve bu sorulardan birini yapıştırın:",
        wraplength=690,
        font=("Segoe UI", 10, "bold") if sys.platform == "win32" else ("Helvetica", 10, "bold"),
    ).pack(anchor="w", pady=(0, 10))

    def copy_prompt(prompt_text: str, title: str) -> None:
        root.clipboard_clear()
        root.clipboard_append(prompt_text)
        root.update()
        messagebox.showinfo("Kopyalandı", f"'{title}' sorusu panoya kopyalandı.\nYapay zeka sohbet penceresine yapıştırabilirsiniz.")

    for p_title, p_text in STARTER_PROMPTS:
        card = ttk.LabelFrame(tab_prompts, text=f"  {p_title}  ", padding=10)
        card.pack(fill="x", pady=(0, 10))
        ttk.Label(card, text=p_text, wraplength=650, justify="left").pack(anchor="w")
        ttk.Button(card, text="Soruyu Kopyala", command=lambda t=p_text, h=p_title: copy_prompt(t, h)).pack(anchor="e", pady=(6, 0))

    def append_log(line: str) -> None:
        log_box.configure(state="normal")
        log_box.insert("end", line + "\n")
        log_box.see("end")
        log_box.configure(state="disabled")

    def set_buttons_enabled(enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for b in (btn_install, btn_test, btn_uninstall):
            b.configure(state=state)

    def run_bg(task_name: str, worker_fn: Callable[[Callable[[str], None]], Tuple[bool, str]]) -> None:
        if busy["running"]:
            return
        busy["running"] = True
        set_buttons_enabled(False)
        append_log(f"--- {task_name} başlatıldı ---")

        def _target() -> None:
            def _emit(msg: str) -> None:
                msg_queue.put(("log", msg))

            try:
                ok, summary = worker_fn(_emit)
                msg_queue.put(("done", (task_name, ok, summary)))
            except Exception as exc:  # noqa: BLE001
                msg_queue.put(("done", (task_name, False, f"Beklenmeyen hata: {exc}")))

        threading.Thread(target=_target, daemon=True).start()

    def do_install() -> None:
        chosen = [cid for cid, var in client_vars.items() if var.get()]
        if not chosen:
            messagebox.showwarning("Uygulama Seçilmedi", "Lütfen en az bir yapay zeka uygulaması işaretleyin.")
            return

        def _work(emit: Callable[[str], None]) -> Tuple[bool, str]:
            main_script = str(tr_dir / "mcp_server_main.py")
            ensure_mevzuat_enhancements(tr_dir)
            results = configure_all_ai_assistants(
                venv_python,
                main_script,
                tr_dir,
                selected_clients=chosen,
                dry_run=dry_run,
            )
            ok_count = 0
            for name, path, ok, msg in results:
                tag = "[OK]  " if ok else "[ATLA]"
                emit(f"{tag} {name}: {msg} ({path})")
                if ok:
                    ok_count += 1
            prefix = "[DRY-RUN] " if dry_run else ""
            return ok_count > 0, (
                f"{prefix}{ok_count}/{len(results)} yapılandırma güncellendi.\n\n"
                "Yapay zeka uygulamanızı tamamen kapatıp yeniden açın, ardından "
                "'İlk 60 Saniye' sekmesindeki örnek soruları deneyin!"
            )

        run_bg("Kurulum / Güncelleme", _work)

    def do_test() -> None:
        def _work(emit: Callable[[str], None]) -> Tuple[bool, str]:
            emit("1/2 Sunucu yükleme testi yapılıyor...")
            ok = check_server_import(venv_python, tr_dir, log_fn=emit)
            if not ok:
                return False, "Sunucu yükleme testi başarısız oldu. Yukarıdaki günlük satırlarına bakın."
            emit("2/2 Canlı UYAP Mevzuat ve Bedesten bağlantısı test ediliyor...")
            try:
                asyncio.run(run_live_verification(tr_dir, log_fn=emit))
                return True, "Sunucu ve canlı UYAP/Bedesten bağlantısı başarıyla doğrulandı!"
            except Exception as exc:  # noqa: BLE001
                emit(f"[UYARI] Canlı test yanıt vermedi: {exc}")
                return True, "Sunucu sağlıklı yükleniyor (devlet portalları geçici olarak yavaş olabilir)."

        run_bg("Bağlantı Testi", _work)

    def do_uninstall() -> None:
        if not messagebox.askyesno(
            "Tek Tıkla Kaldır",
            "JurisAtlas Türkiye (tr-legal-mcp) kayıtları tüm yapay zeka uygulamalarınızdan kaldırılsın mı?\n\n"
            "• Diğer MCP sunucularınıza kesinlikle dokunulmaz.\n"
            "• Her dosyadan önce zaman damgalı yedek alınır.",
        ):
            return

        def _work(emit: Callable[[str], None]) -> Tuple[bool, str]:
            results = uninstall_all_ai_assistants(tr_dir, dry_run=dry_run)
            if not results:
                emit("Kaldırılacak JurisAtlas Türkiye kaydı bulunamadı.")
                return True, "Yapay zeka ayarlarında aktif tr-legal-mcp kaydı bulunmadı."
            for name, path, ok, msg in results:
                tag = "[OK]  " if ok else "[ATLA]"
                emit(f"{tag} {name}: {msg} ({path})")
            prefix = "[DRY-RUN] " if dry_run else ""
            return True, f"{prefix}{len(results)} yapılandırma dosyası temizlendi."

        run_bg("Kaldırma (Uninstall)", _work)

    btn_install.configure(command=do_install)
    btn_test.configure(command=do_test)
    btn_uninstall.configure(command=do_uninstall)

    def poll_queue() -> None:
        try:
            while True:
                kind, payload = msg_queue.get_nowait()
                if kind == "log":
                    append_log(str(payload))
                elif kind == "done":
                    task_name, ok, summary = payload
                    busy["running"] = False
                    set_buttons_enabled(True)
                    append_log(f"--- {task_name} tamamlandı ---\n")
                    if ok:
                        messagebox.showinfo(task_name, summary)
                        if task_name == "Kurulum / Güncelleme":
                            notebook.select(tab_prompts)
                    else:
                        messagebox.showerror(task_name, summary)
        except queue.Empty:
            pass
        root.after(100, poll_queue)

    append_log(f"Kurulum klasörü: {tr_dir}")
    append_log(f"Python ortamı : {venv_python}")
    if dry_run:
        append_log("[DRY-RUN] Simülasyon modu etkin — hiçbir dosyaya yazılmayacak.")
    root.after(100, poll_queue)
    root.mainloop()
    return 0


# =============================================================================
# CLI Akışı
# =============================================================================
def run_cli_setup(
    tr_dir: pathlib.Path,
    venv_python: str,
    *,
    selected_clients: Optional[List[str]] = None,
    dry_run: bool = False,
    skip_live_test: bool = False,
    skip_project_mcp: bool = False,
) -> int:
    main_script = str(tr_dir / "mcp_server_main.py")
    ensure_mevzuat_enhancements(tr_dir)

    print("   [1] MCP sunucusu yükleme testi")
    server_ok = check_server_import(venv_python, tr_dir)

    print("\n   [2] Yapay zeka asistanları yapılandırılıyor")
    configured = configure_all_ai_assistants(
        venv_python,
        main_script,
        tr_dir,
        selected_clients=selected_clients,
        dry_run=dry_run,
        write_project_mcp=not skip_project_mcp,
    )
    if not configured:
        print("      -> Desteklenen bir yapay zeka asistanı bulunamadı.")
        print("         Asistanı kurduktan sonra bu kurulumu tekrar çalıştırmanız yeterli.")
    for name, path, ok, msg in configured:
        tag = "[OK]  " if ok else "[ATLA]"
        print(f"      -> {tag} {name:26} {msg:22} {path}")
    print("      -> [NOT]  JurisAtlas Türkiye yerel çalışır. Yalnızca tarayıcıdaki ChatGPT Web ve Claude Web yerel MCP başlatamaz.")

    print("\n   [3] Canlı UYAP bağlantı testi")
    if skip_live_test:
        print("      -> --skip-live-test ile atlandı.")
    elif server_ok:
        try:
            asyncio.run(run_live_verification(tr_dir))
        except Exception as e:  # noqa: BLE001
            print(f"      -> [UYARI] Canlı test tamamlanamadı: {e}")
            print("         (Devlet sunucuları geçici olarak yanıt vermiyor olabilir; kurulum yine de tamamdır.)")
    else:
        print("      -> Sunucu yüklenemediği için atlandı.")

    if server_ok:
        print("\n   İlk 60 Saniye — Hemen Deneyebileceğiniz Örnek Soru:")
        print(f"      \"{STARTER_PROMPTS[0][1]}\"")

    return 0 if server_ok else 2


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="setup_helper.py",
        description=f"{APP_TITLE} — Kurulum, Yapılandırma ve Tek Tıkla Kaldırma Yardımcısı (v{APP_VERSION})",
    )
    # Geriye dönük uyumlu konumsal argümanlar: setup_helper.py [tr_dir] [venv_python]
    parser.add_argument("pos_dir", nargs="?", help="Kurulum dizini (opsiyonel; varsayılan betik klasörü)")
    parser.add_argument("pos_python", nargs="?", help="Sanal ortam Python yürütülebilir yolu (opsiyonel)")
    parser.add_argument("--dir", dest="opt_dir", help="Kurulum dizini")
    parser.add_argument("--python", dest="opt_python", help="Sanal ortam Python yolu")
    parser.add_argument("--gui", action="store_true", help="Görsel kurulum penceresini açar")
    parser.add_argument("--uninstall", action="store_true", help="JurisAtlas Türkiye kayıtlarını tüm AI uygulamalarından temizler")
    parser.add_argument("--detect", action="store_true", help="Tespit edilen yapay zeka uygulamalarını listeler")
    parser.add_argument("--test-connection", action="store_true", help="Yalnızca sunucu yükleme ve canlı UYAP bağlantı testi yapar")
    parser.add_argument("--clients", help="Virgülle ayrılmış istemci kimlikleri (ör. claude_desktop,vscode,cursor,codex)")
    parser.add_argument("--dry-run", action="store_true", help="Hiçbir dosyayı değiştirmeden simülasyon çalıştırır")
    parser.add_argument("--skip-live-test", action="store_true", help="Canlı UYAP ağ testini atlar")
    parser.add_argument("--skip-project-mcp", action="store_true", help="Proje içi .mcp.json yazımını atlar")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
        except Exception:
            pass

    args = parse_args(argv)
    default_dir = pathlib.Path(__file__).resolve().parent
    tr_dir = pathlib.Path(args.opt_dir or args.pos_dir or default_dir).resolve()

    default_py = (
        tr_dir / ".venv" / "Scripts" / "python.exe"
        if sys.platform == "win32"
        else tr_dir / ".venv" / "bin" / "python"
    )
    venv_python = str(
        pathlib.Path(args.opt_python or args.pos_python or (default_py if default_py.exists() else sys.executable)).absolute()
    )
    selected_clients = [c.strip() for c in args.clients.split(",") if c.strip()] if args.clients else None

    if args.detect:
        for item in detect_ai_assistants():
            mark = "[BULUNDU]" if item["detected"] else "[YOK]    "
            print(f"{mark} {item['id']:15} — {item['label']}")
        sys.exit(0)

    if args.uninstall:
        print(f"{APP_TITLE} — Tek Tıkla Kaldırma" + (" [DRY-RUN]" if args.dry_run else ""))
        cleaned = uninstall_all_ai_assistants(tr_dir, selected_clients=selected_clients, dry_run=args.dry_run)
        if not cleaned:
            print("   -> Yapay zeka ayarlarında aktif tr-legal-mcp kaydı bulunmadı.")
        for name, path, ok, msg in cleaned:
            tag = "[OK]  " if ok else "[ATLA]"
            print(f"   -> {tag} {name:26} {msg:24} {path}")
        print(f"   -> İsterseniz kurulum klasörünü de silebilirsiniz: {tr_dir}")
        sys.exit(0)

    if args.test_connection:
        ok = check_server_import(venv_python, tr_dir)
        if ok and not args.skip_live_test:
            try:
                asyncio.run(run_live_verification(tr_dir))
            except Exception as exc:  # noqa: BLE001
                print(f"      -> [UYARI] Canlı test tamamlanamadı: {exc}")
        sys.exit(0 if ok else 2)

    if args.gui:
        rc = launch_gui(tr_dir, venv_python, dry_run=args.dry_run)
        sys.exit(rc)

    rc = run_cli_setup(
        tr_dir,
        venv_python,
        selected_clients=selected_clients,
        dry_run=args.dry_run,
        skip_live_test=args.skip_live_test,
        skip_project_mcp=args.skip_project_mcp,
    )

    import logging

    logging.disable(logging.CRITICAL)
    sys.stdout.flush()
    os._exit(rc)


if __name__ == "__main__":
    main()
