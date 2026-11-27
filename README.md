# JurisAtlas Türkiye (`tr-legal-mcp`) — Türk Hukuku, Yüksek Yargı & UYAP Mevzuat Asistanı

> [English Documentation](docs/README.en.md) · [Güvenlik ve Gizlilik (SECURITY.md)](SECURITY.md) · [Ayrıntılı Kurulum Rehberi](KURULUM_REHBERI.md) · [JurisAtlas Ana Sayfa (43 Hukuk Sistemi)](https://github.com/jurisatlas)

**Yapay zekâ asistanınızı (Claude, Cursor, VS Code, Google Antigravity, Windsurf, LM Studio vb.) doğrudan Türkiye'nin resmî yargı kararlarına, UYAP Mevzuat'a, Resmî Gazete'ye ve 13 düzenleyici kurum arşivine bağlayın.**

Tek bir ücretsiz kurulumla yapay zekânız artık uydurma karar numarası üretmek yerine doğrudan **Yargıtay, Danıştay, Anayasa Mahkemesi, İstinaf (BAM), UYAP Emsal, Uyuşmazlık Mahkemesi, Sayıştay, AİHM, UYAP Mevzuat, Resmî Gazete, KVKK, Rekabet Kurumu, KİK, BDDK, SPK, EPDK, BTK, GİB, HSK, KDK, TBB, Reklam Kurulu ve Sigorta Tahkim** resmî kayıtlarını tarayarak yanıt verir.

---

> [!IMPORTANT]
> ### Bilgisayarımı Bozar mı? — Güven ve Gizlilik Özeti
>
> - **Salt Okunur (Read-Only):** Yalnızca kamuya açık resmî Türk devlet ve yargı portallarında okuma amaçlı arama yapar. Hiçbir sisteme veri göndermez veya kayıt değiştirmez.
> - **Kişisel Dosyalarınıza Asla Dokunmaz:** Word/UDF dilekçelerinizi, PDF'lerinizi, müvekkil klasörlerinizi, Masaüstü/Belgeler dizinlerinizi veya OneDrive/Google Drive dosyalarınızı **okumaz, taramaz, yüklemez**.
> - **Bilgisayarınızda Yerel Çalışır:** Sorularınız üçüncü taraf bir JurisAtlas sunucusundan geçmez. Hesap açma, abonelik, telemetri veya API anahtarı gerekmez (**%100 Ücretsiz & MIT Açık Kaynak**).
> - **Güvenli Ayar & Zaman Damgalı Yedek:** Yalnızca seçtiğiniz yapay zekâ uygulamasının ayar dosyasına tek bir kayıt ekler; her değişiklikten önce otomatik `*.bak.YYYYMMDD-HHMMSS` yedeği alır. Okunamayan ayar dosyalarına asla dokunmaz.
> - **Tek Tıkla Kaldırılır:** İstediğiniz an tek tıkla veya tek komutla tüm yapay zekâ ayarlarınızdan iz bırakmadan kaldırabilirsiniz. Ayrıntılar: [`SECURITY.md`](SECURITY.md).

---

## 3 Adımda Kolay Kurulum (Kod veya Terminal Bilmeden)

### Seçenek A — Tek Dosyayı İndirip Çift Tıklama (Tüm Yapay Zekâlar — ZIP Ayıklama Gerekmez!)

Sadece işletim sisteminize uygun **tek kurulum dosyasını** indirin ve çift tıklayın; bu tek dosya gerekli tüm bileşenleri GitHub üzerinden arka planda otomatik indirir, kalıcı klasöre kurar ve bilgisayarınızdaki yapay zekâ uygulamalarını otomatik yapılandırır:

- **Windows:** 👉 [**`Click_Here_To_Install_Windows.bat` İndir**](https://github.com/jurisatlas/tr-legal-mcp/releases/latest/download/Click_Here_To_Install_Windows.bat) *(veya isteğe bağlı [tam ZIP arşivi](https://github.com/jurisatlas/tr-legal-mcp/archive/refs/heads/main.zip))*
- **macOS:** 👉 [**`Click_Here_To_Install_Mac.command` İndir**](https://github.com/jurisatlas/tr-legal-mcp/releases/latest/download/Click_Here_To_Install_Mac.command) *(sağ tık → **Aç**; veya isteğe bağlı [tam ZIP arşivi](https://github.com/jurisatlas/tr-legal-mcp/archive/refs/heads/main.zip))*
- Kurulum tamamlandığında kullandığınız yapay zekâ uygulamasını **tamamen kapatıp yeniden açın** (Windows Claude: saat yanındaki simgeye sağ tık → *Quit*; macOS: `Cmd + Q`).

### Seçenek B — Claude Desktop İçin Tek Tık Eklenti (`.mcpb`)

1. **[Son Sürüm Sayfasından](https://github.com/jurisatlas/tr-legal-mcp/releases/latest)** **`tr-legal-mcp.mcpb`** dosyasını indirin.
2. **Claude Desktop** uygulamasını açın → **Ayarlar (Settings) → Eklentiler (Extensions)** bölümüne sürükleyin veya dosyaya çift tıklayın.
3. **Yükle (Install)** düğmesine tıklayın ve Claude Desktop'ı tamamen kapatıp yeniden açın. **Hepsi bu kadar!**

### Seçenek C — MCP Bağlantısı / JSON ile Doğrudan Bağlama

Yapay zekâ uygulamanızda (Cursor, VS Code, Claude Desktop, Windsurf, LM Studio vb.) kendi MCP ayarlarınızı elle yönetmek isterseniz, aşağıdaki **Geliştiriciler ve Hukuk Bürosu BT Ekipleri İçin** bölümündeki hazır `uvx` JSON/TOML bloğunu doğrudan kopyalayıp yapıştırabilirsiniz (Git kurulumu gerekmez; paket doğrudan GitHub arşiv bağlantısından çalışır). Ayrıca [JurisAtlas Kurulum Sihirbazı (`jurisatlas.github.io`)](https://jurisatlas.github.io) üzerinden tek tık Cursor / VS Code bağlantısı oluşturabilirsiniz.

<details>
<summary><strong>Windows "Bilgisayarınızı korudu" (SmartScreen) veya macOS "Doğrulanamayan geliştirici" uyarısı çıkarsa ne yapmalıyım?</strong></summary>

Ücretsiz ve açık kaynaklı topluluk yazılımları, yıllık yüksek maliyetli ticari kod imzalama sertifikası satın almadığı için Windows ve macOS ilk çalıştırmada standart bir güvenlik penceresi gösterir. Bu normaldir; tüm kaynak kod bu depoda açıkça denetlenebilir durumdadır.

- **Windows (SmartScreen):** Mavi uyarı penceresinde **"Ek bilgi" (More info)** bağlantısına, ardından **"Yine de çalıştır" (Run anyway)** düğmesine tıklayın.
- **macOS (Gatekeeper):** Dosyaya çift tıklamak yerine **sağ tıklayıp → "Aç" (Open)** seçin. macOS 15+ (Sequoia ve sonrası) sürümlerde *Sistem Ayarları → Gizlilik ve Güvenlik* ekranının altından **"Yine de Aç"** düğmesine basabilirsiniz.
- **Uyarı penceresi hiç çıkmasın isterseniz:** Claude Desktop kullanıyorsanız yukarıdaki **Seçenek B (`.mcpb` eklentisi)** yöntemini kullanabilirsiniz.

</details>

<details>
<summary><strong>Tek Tıkla Kaldırma (Uninstall)</strong></summary>

JurisAtlas Türkiye'yi istediğiniz zaman diğer yapay zekâ araçlarınıza hiç dokunmadan kaldırabilirsiniz:

- **Claude Desktop (`.mcpb`):** *Ayarlar → Eklentiler → JurisAtlas Türkiye → Kaldır (Uninstall)*.
- **Görsel Kurulum Penceresi:** `setup_helper.py --gui` içindeki **"Tek Tıkla Kaldır (Uninstall)"** düğmesine tıklayın.
- **Windows / macOS Komut Satırı:**
  - Windows: `%LOCALAPPDATA%\JurisAtlas\tr-legal-mcp\.venv\Scripts\python.exe %LOCALAPPDATA%\JurisAtlas\tr-legal-mcp\setup_helper.py --uninstall`
  - macOS/Linux: `~/.jurisatlas/tr-legal-mcp/.venv/bin/python ~/.jurisatlas/tr-legal-mcp/setup_helper.py --uninstall`
- Kurulum dosyalarını tamamen silmek için `%LOCALAPPDATA%\JurisAtlas\tr-legal-mcp` (Windows) veya `~/.jurisatlas/tr-legal-mcp` (macOS/Linux) klasörünü silebilirsiniz.

</details>

---

## İlk 60 Saniye — Hemen Kopyalayıp Deneyebileceğiniz 3 Hukuki Soru

Kurulumdan sonra yapay zekâ uygulamanızı kapatıp açın ve şu sorulardan birini doğrudan sohbet kutusuna yapıştırın:

1. **Yargıtay & Türk Borçlar Kanunu (Kira Tespiti):**
   > `6098 sayılı Türk Borçlar Kanunu madde 344 kapsamındaki kira tespit davalarına ilişkin güncel Yargıtay Hukuk Genel Kurulu ve 3. Hukuk Dairesi emsal kararlarını bul, esas ve karar numaralarıyla özetle.`

2. **Anayasa Mahkemesi Bireysel Başvuru & Danıştay:**
   > `Anayasa Mahkemesi bireysel başvuru kararlarında makul sürede yargılanma hakkı ihlali ölçütlerini ve güncel Danıştay idari yargı içtihatlarını karşılaştırmalı olarak listele.`

3. **KVKK Kurul Kararları & Mevzuat:**
   > `6698 sayılı KVKK kapsamında açık rıza ve veri ihlali bildirimine ilişkin güncel KVKK Kurul kararları ile ilgili yürürlükteki mevzuat maddelerini getir.`

---

## Kapsam: 3 Kademeli Türk Yargı Hiyerarşisi ve 24 Resmî Kurum (58 Araç)

### Türkiye'nin 3 Kademeli Yargı Örgütü Kapsamı

| Yargı Kademesi | Kapsanan Mahkemeler | Resmî Kaynak & Modüller |
| :--- | :--- | :--- |
| **1. Kademe — İlk Derece Mahkemeleri** | Asliye Hukuk, Sulh Hukuk, Asliye Ticaret, İş, Aile, Tüketici, İcra, Asliye Ceza, Ağır Ceza, İdare ve Vergi Mahkemeleri | UYAP Emsal (`emsal.uyap.gov.tr`), UYAP Bedesten (`bedesten.adalet.gov.tr`) |
| **2. Kademe — İstinaf (Bölge Mahkemeleri)** | Bölge Adliye Mahkemeleri (**BAM** — Hukuk & Ceza Daireleri) ve Bölge İdare Mahkemeleri (**BİM**) | UYAP Bedesten Birleşik İçtihat & UYAP Emsal |
| **3. Kademe — Yüksek Yargı & Anayasal / Uluslararası** | **Anayasa Mahkemesi** (Norm Denetimi & Bireysel Başvuru), **Yargıtay** (Daireler, HGK/CGK), **Danıştay** (Daireler, İDDK/VDDK), **Uyuşmazlık Mahkemesi**, **Sayıştay** ve **AİHM (HUDOC)** | Resmî Yargıtay, Danıştay, AYM, Uyuşmazlık, Sayıştay, HUDOC API'leri |

### 24 Türk Hukuk, Mevzuat ve Düzenleyici Kurum Modülü

| Kategori | # | Kurum / Modül | Resmî Kaynak | Başlıca MCP Araçları |
| :--- | :-: | :--- | :--- | :--- |
| **Yargı & İçtihat (8)** | 1 | **Yargıtay** (`yargitay_mcp_module`) | `karararama.yargitay.gov.tr` | Bedesten & Resmî Yargıtay araması, daire/kurul filtreleme |
| | 2 | **Danıştay** (`danistay_mcp_module`) | `karararama.danistay.gov.tr` | İdari yargı daireleri, İDDK/VDDK karar araması |
| | 3 | **Anayasa Mahkemesi** (`anayasa_mcp_module`) | `kararlarbilgibankasi.anayasa.gov.tr` | `search_anayasa_unified`, `get_anayasa_document_unified` (Norm & Bireysel Başvuru) |
| | 4 | **UYAP Emsal** (`emsal_mcp_module`) | `emsal.uyap.gov.tr` | `search_emsal_detailed_decisions`, `get_emsal_document_markdown` |
| | 5 | **UYAP Bedesten Birleşik İçtihat** (`bedesten_mcp_module`) | `bedesten.adalet.gov.tr` | `ictihat_ara`, `ictihat_getir`, `karar_atif_zinciri`, `search_bedesten_unified`, `get_bedesten_document_markdown` |
| | 6 | **Uyuşmazlık Mahkemesi** (`uyusmazlik_mcp_module`) | `kararlar.uyusmazlik.gov.tr` | `search_uyusmazlik_decisions`, `get_uyusmazlik_document_markdown_from_url` |
| | 7 | **Sayıştay** (`sayistay_mcp_module`) | `www.sayistay.gov.tr` | `search_sayistay_unified`, `get_sayistay_document_unified` (Genel Kurul, Temyiz, Daire) |
| | 8 | **AİHM — Avrupa İnsan Hakları Mahkemesi** (`aihm_mcp_module`) | `hudoc.echr.coe.int` | `aihm_ictihat_ara`, `get_aihm_document` |
| **Mevzuat & Gazete (2)** | 9 | **UYAP Mevzuat Bilgi Sistemi** (`mevzuat_mcp_module`) | `mevzuat.gov.tr` / `bedesten.adalet.gov.tr` | `mevzuat_ara`, `mevzuat_madde_agaci`, `mevzuat_madde_getir`, `get_mevzuat_document`, `mevzuat_icinde_ara` |
| | 10 | **Resmî Gazete** (`resmigazete_mcp_module`) | `www.resmigazete.gov.tr` | `resmi_gazete_fihrist`, `resmi_gazete_madde_getir`, `resmi_gazete_ara` |
| **Düzenleyici & Denetleyici Kurumlar (13)** | 11 | **Kamu İhale Kurumu (KİK / EKAP)** (`kik_mcp_module`) | `ekapv2.kik.gov.tr` | `search_kik_v2_decisions`, `get_kik_v2_document_markdown` |
| | 12 | **Rekabet Kurumu** (`rekabet_mcp_module`) | `www.rekabet.gov.tr` | `search_rekabet_kurumu_decisions`, `get_rekabet_kurumu_document` |
| | 13 | **KVKK (Kişisel Verileri Koruma Kurumu)** (`kvkk_mcp_module`) | `www.kvkk.gov.tr` | `search_kvkk_decisions`, `get_kvkk_document_markdown` |
| | 14 | **BDDK** (`bddk_mcp_module`) | `www.bddk.org.tr` | `search_bddk_decisions`, `get_bddk_document_markdown` |
| | 15 | **BTK** (`btk_mcp_module`) | `www.btk.gov.tr` | `search_btk_decisions`, `get_btk_document_markdown` |
| | 16 | **EPDK** (`epdk_mcp_module`) | `epdk.gov.tr` | `search_epdk_decisions`, `get_epdk_document_markdown` |
| | 17 | **GİB (Gelir İdaresi Başkanlığı Özelgeleri)** (`gib_mcp_module`) | `gib.gov.tr` | `search_gib_ozelge`, `get_gib_ozelge_document_markdown` |
| | 18 | **HSK (Hâkimler ve Savcılar Kurulu)** (`hsk_mcp_module`) | `www.hsk.gov.tr` | `search_hsk_decisions`, `get_hsk_document_markdown` |
| | 19 | **KDK (Kamu Denetçiliği Kurumu / Ombudsmanlık)** (`kdk_mcp_module`) | `kararlar.ombudsman.gov.tr` | `search_kdk_decisions`, `get_kdk_document_markdown` |
| | 20 | **Reklam Kurulu (Ticaret Bakanlığı)** (`reklam_mcp_module`) | `ticaret.gov.tr` | `list_reklam_bultenleri`, `search_reklam_bulten_ici`, `get_reklam_bulteni_markdown` |
| | 21 | **Sigorta Tahkim Komisyonu** (`sigorta_tahkim_mcp_module`) | `www.sigortatahkim.org` | `search_sigorta_tahkim_decisions`, `get_sigorta_tahkim_document_markdown`, `search_within_sigorta_tahkim_issue` |
| | 22 | **SPK (Sermaye Piyasası Kurulu)** (`spk_mcp_module`) | `spk.gov.tr` | `search_spk_decisions`, `get_spk_document_markdown`, `list_spk_bultenleri` |
| | 23 | **TBB (Türkiye Barolar Birliği Disiplin Kurulu)** (`tbb_mcp_module`) | `www.barobirlik.org.tr` | `search_tbb_decisions`, `get_tbb_document_markdown` |
| **Semantik Arama (1)** | 24 | **Semantik İçtihat Arama** (`semantic_search`) | Opsiyonel yerel/OpenRouter gömme | `ictihat_semantik_ara`, `search_bedesten_semantic`, `ictihat_benzer_bul` |

> Ayrıca 4 yerleşik Türkçe hukuki araştırma şablonu (`@app.prompt`: `turk_hukuku_ictihat_ve_mevzuat_arastirmasi`, `dilekce_atif_dogrulama`, `turk_yargi_hiyerarsisi_haritasi`, `duzenleyici_kurum_uyum_kontrolu`) ve sunucu sağlık kontrol aracı (`check_government_servers_health`) dahildir.

---

## Desteklenen Yapay Zekâ Uygulamaları

Kurulum yardımcısı yalnızca bilgisayarınızda tespit edilen uygulamaları otomatik yapılandırır:

| Uygulama | Yapılandırma Dosyası | Biçim |
| :--- | :--- | :--- |
| **Claude Desktop** (Klasik & Windows Store MSIX) | `claude_desktop_config.json` *(veya `.mcpb` eklentisi)* | `mcpServers` |
| **Claude Code** (CLI & Desktop Code Sekmesi) | `~/.claude.json` | `mcpServers` (`stdio`) |
| **Google Antigravity & Gemini CLI** | `~/.gemini/antigravity/mcp_config.json`, `config/mcp_config.json`, `settings.json` | `mcpServers` |
| **VS Code** (GitHub Copilot MCP, Cline, Roo Code) | `Code/User/mcp.json` (`servers` + `stdio`) ve eklenti ayarları | `servers` / `mcpServers` |
| **Cursor** | `~/.cursor/mcp.json` | `mcpServers` |
| **Windsurf** | `~/.codeium/windsurf/mcp_config.json` | `mcpServers` |
| **OpenAI Codex CLI** | `~/.codex/config.toml` | `[mcp_servers."tr-legal-mcp"]` |
| **LM Studio** | `~/.lmstudio/mcp.json` | `mcpServers` |
| **Continue.dev** | `~/.continue/mcpServers/tr-legal-mcp.json` | `mcpServers` |
| **OpenCode, Kimi Code, Hermes Agent** | `opencode.json`, `~/.kimi-code/mcp.json`, `~/.hermes/config.yaml` | `mcp` / `mcpServers` / YAML |

> **Not:** ChatGPT Desktop ve Claude Web (`claude.ai`) yerel JSON yapılandırma dosyası yerine **Uzak HTTPS Bağlayıcısı (Remote Connector)** kullanır; kurulum betiği bu uygulamalar için sahte yerel dosya oluşturmaz.

---

## Hukuki Uyarı

JurisAtlas Türkiye (`tr-legal-mcp`) yalnızca bir **hukuki araştırma ve atıf doğrulama yardımcısıdır**. Hukuki mütalaa veya avukatlık hizmeti yerine geçmez. Resmî devlet portallarında geçici erişim kesintileri veya mevzuat güncelleme gecikmeleri yaşanabileceğinden, dava dilekçelerinde veya resmî görüşlerde kullanmadan önce karar ve kanun metinlerini birincil resmî kaynaklardan teyit etmeniz gerekir.

---

## Geliştiriciler ve Hukuk Bürosu BT Ekipleri İçin

<details>
<summary><strong>Komut Satırı Kurulumu, <code>uvx</code>, Manuel JSON Yapılandırması ve Geliştirme</strong></summary>

### Tek Satırda Komut Satırı Kurulumu

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1 | iex
```

**macOS / Linux (Terminal):**
```bash
curl -fsSL https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.sh | bash
```

**Görsel Kurulum Penceresi (GUI) ile Açma:**
```powershell
# Kurulum tamamlandıktan sonra:
& "$env:LOCALAPPDATA\JurisAtlas\tr-legal-mcp\.venv\Scripts\python.exe" "$env:LOCALAPPDATA\JurisAtlas\tr-legal-mcp\setup_helper.py" --gui
```

### `uvx` ile Doğrudan Çalıştırma (Git Gerektirmez)

```json
{
  "mcpServers": {
    "tr-legal-mcp": {
      "command": "uvx",
      "args": [
        "--from",
        "https://github.com/jurisatlas/tr-legal-mcp/archive/refs/heads/main.zip",
        "tr-legal-mcp"
      ],
      "env": {
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1"
      }
    }
  }
}
```

> **VS Code (`Code/User/mcp.json`) için:** Üst düzey anahtar `"servers"` ve sunucu içinde `"type": "stdio"` kullanılmalıdır (`setup_helper.py` bunu otomatik uygular).
>
> **Geriye Dönük Uyumluluk:** Eski `yargi-mcp` konsol komut takma adı `pyproject.toml` içinde korunmuştur (`tr-legal-mcp` ve `yargi-mcp` aynı sunucuyu başlatır).

### Yerel Test ve `.mcpb` Paket Derleme

```bash
uv run --extra dev pytest -v
python scripts/build_mcpb.py
```

### Lisans ve Katkı

MIT Lisansı ile dağıtılır ([`LICENSE`](LICENSE)). Asıl `yargi-mcp` projesini geliştiren [`ailurophile99`](https://github.com/ailurophile99/yargi-mcp) katkıları üzerine JurisAtlas v2.0 ekosisteminin 43. hukuk sistemi olarak inşa edilmiştir.

</details>
