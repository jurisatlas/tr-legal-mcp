# JurisAtlas Türkiye (`tr-legal-mcp`) — Ayrıntılı Kurulum ve Kaldırma Rehberi

Bu sunucu; **Claude Desktop (Klasik & Microsoft Store MSIX)**, **Claude Code**, **Google Antigravity**, **Gemini CLI**, **VS Code (Copilot MCP / Cline / Roo Code)**, **Cursor**, **Windsurf**, **OpenAI Codex CLI**, **LM Studio**, **Continue.dev**, **OpenCode**, **Kimi Code** ve **Hermes Agent** ile tam uyumludur.

---

## 1. Yöntem: Claude Desktop Tek Tık Eklenti (`.mcpb` — En Kolay)

1. [Releases](https://github.com/jurisatlas/tr-legal-mcp/releases/latest) sayfasından `tr-legal-mcp.mcpb` dosyasını indirin.
2. Claude Desktop → **Ayarlar → Eklentiler (Extensions)** alanına sürükleyin veya çift tıklayın.
3. Kurulum tamamlandıktan sonra Claude Desktop'ı kapatıp yeniden açın.

---

## 2. Yöntem: Tek Dosya İndirip Çift Tıklamayla Kurulum (Windows & macOS — ZIP Gerekmez!)

Sadece işletim sisteminize uygun tek dosyayı indirip çift tıklamanız yeterlidir; gerekli tüm dosyalar GitHub üzerinden arka planda otomatik indirilir:

- **Windows:** [`Click_Here_To_Install_Windows.bat`](https://github.com/jurisatlas/tr-legal-mcp/releases/latest/download/Click_Here_To_Install_Windows.bat) *(veya `kurulum_windows.bat`)* dosyasına çift tıklayın.
- **macOS:** [`Click_Here_To_Install_Mac.command`](https://github.com/jurisatlas/tr-legal-mcp/releases/latest/download/Click_Here_To_Install_Mac.command) *(veya `kurulum_macos.command`)* dosyasına **sağ tıklayıp → Aç** seçin.
- *(İsteğe bağlı olarak tam ZIP arşivini indirseniz bile, başlatıcı dosyalar eksik dosya görürse GitHub'dan arka planda otomatik tamamlar.)*
- Tüm dosyalar `Downloads` klasörünüzden bağımsız kalıcı dizine kurulur:
  - **Windows:** `%LOCALAPPDATA%\JurisAtlas\tr-legal-mcp`
  - **macOS / Linux:** `~/.jurisatlas/tr-legal-mcp`

---

## 3. Yöntem: Tek Satır Komutla Kurulum

### Windows (PowerShell)
```powershell
irm https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1 | iex
```

### macOS / Linux (Terminal)
```bash
curl -fsSL https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.sh | bash
```

---

## Görsel Kurulum Penceresi (`--gui`), Bağlantı Testi ve Tek Tıkla Kaldırma

Kurulumdan sonra `setup_helper.py` aracını doğrudan aşağıdaki modlarda çalıştırabilirsiniz:

| İşlem | Komut (Windows Örneği) |
| :--- | :--- |
| **Görsel Kurulum Penceresi (GUI)** | `python setup_helper.py --gui` |
| **Kurulu Yapay Zekâları Listele** | `python setup_helper.py --detect` |
| **Bağlantı & Canlı UYAP Testi** | `python setup_helper.py --test-connection` |
| **Simülasyon (Dosya Değiştirmeden)** | `python setup_helper.py --dry-run` |
| **Tek Tıkla Kaldır (Uninstall)** | `python setup_helper.py --uninstall` |

---

## Otomatik Yapılandırılan Dosyalar & Güvenlik Garantileri

- Her ayar dosyası değiştirilmeden önce **zaman damgalı yedek** (`<dosya>.bak.YYYYMMDD-HHMMSS`) oluşturulur.
- JSON/JSONC yorumları ve UTF-8 BOM korunarak okunur; bozuk/okunamayan ayar dosyalarına **asla dokunulmaz**.
- **VS Code (`Code/User/mcp.json`):** Üst düzey `"servers"` anahtarı ve `"type": "stdio"` şeması kullanılır.
- **OpenAI Codex CLI (`~/.codex/config.toml`):** Windows ters eğik çizgileri güvenle kaçışlanır ve tekrarlı çalıştırmalarda bozulmaz.
- **ChatGPT Desktop & Claude Web (`claude.ai`):** Yerel dosya yerine Uzak HTTPS Bağlayıcısı kullandıkları için sahte yerel JSON dosyası oluşturulmaz.

---

## Sorun Giderme

| Belirti | Çözüm |
| :--- | :--- |
| ZIP önizlemesinin içinden açtım | Sorun değil; başlatıcı bunu fark edip güncel dosyaları GitHub üzerinden arka planda otomatik indirir ve kalıcı klasöre kurar. |
| Sunucu Windows'ta `0xC0000005` hatası veriyor | [Microsoft Visual C++ Redistributable (x64)](https://aka.ms/vs/17/release/vc_redist.x64.exe) kurup kurulumu tekrar çalıştırın. |
| Araçlar asistanda görünmüyor | Asistanı tamamen kapatıp açın (Claude Windows: sistem tepsisi → *Quit*; macOS: `Cmd + Q`). |
| Eski `yargi-mcp` kurulumum vardı | Yeni kurulum eski `yargi-ve-mevzuat-mcp` / `yargi-mcp` kayıtlarını temizleyip `tr-legal-mcp` olarak günceller; komut satırında `yargi-mcp` takma adı da çalışmaya devam eder. |
