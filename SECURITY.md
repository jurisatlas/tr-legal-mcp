# Güvenlik, Gizlilik ve Hukuki Uyarı / Security & Privacy Policy

**JurisAtlas Türkiye (`tr-legal-mcp`)**, avukatlar, hâkimler, akademisyenler ve hukuk bürosu BT ekipleri için müvekkil gizliliğinden veya sistem güvenliğinden ödün vermeden resmî Türk hukuk ve yargı kaynaklarına doğrulanabilir erişim sağlamak amacıyla geliştirilmiştir.

Tüm kaynak kod ve kurulum betikleri **MIT Lisansı ile %100 açık kaynaklıdır** ve kurulumdan önce satır satır incelenebilir.

---

## Neye Dokunur / Neye ASLA Dokunmaz?

| Kategori | `tr-legal-mcp` Neye Dokunur? | `tr-legal-mcp` Neye **ASLA** Dokunmaz? |
| :--- | :--- | :--- |
| **Dosyalar ve Klasörler** | Yalnızca **1 izole yerel araç klasörü** (Windows: `%LOCALAPPDATA%\JurisAtlas\tr-legal-mcp`, macOS/Linux: `~/.jurisatlas/tr-legal-mcp` ve standart `uv` önbelleği). | Word/UDF/PDF dilekçelerinizi, dava dosyalarınızı, Masaüstü/Belgeler/İndirilenler klasörlerinizi veya OneDrive/SharePoint/Google Drive/iCloud içeriğinizi **asla okumaz, taramaz, yüklemez veya değiştirmez**. |
| **Yapay Zekâ Ayarları** | Yalnızca tespit edilen veya seçtiğiniz yapay zekâ uygulamasının MCP yapılandırmasına **`tr-legal-mcp`** kaydını ekler. | Mevcut diğer MCP sunucularınızı veya uygulama tercihlerinizi silmez. Her yazmadan önce **zaman damgalı yedek** (`*.bak.YYYYMMDD-HHMMSS`) alır, atomik dosya değiştirme kullanır ve bozuk/okunamayan dosyalara hiç dokunmaz. |
| **Sistem ve Yetkiler** | Standart kullanıcı yetkisiyle çalışır (**yönetici / root izni gerektirmez**; yalnızca Windows'ta eksik Visual C++ çalışma zamanı varsa isteğe bağlı Microsoft kurulumu önerir). | Windows Kayıt Defterini (Registry), güvenlik duvarını, tarayıcı şifrelerini, çerezleri, e-postaları veya işletim sistemi anahtar zincirini (Keychain) **asla değiştirmez**. |
| **Telemetri ve Hesaplar** | Sıfır kayıt, sıfır zorunlu API anahtarı, sıfır izleme. | Kullanım istatistiği, telemetri, IP kaydı veya kişisel veri **asla toplamaz**. |

---

## Ağ Şeffaflığı ve Veri Akışı

1. **Yalnızca Salt Okunur Resmî Sorgular:** Sunucu yalnızca kamuya açık resmî Türk hukuk, yargı ve düzenleyici kurum portallarına (`mevzuat.gov.tr`, `resmigazete.gov.tr`, `bedesten.adalet.gov.tr`, `karararama.yargitay.gov.tr`, `karararama.danistay.gov.tr`, `emsal.uyap.gov.tr`, `kararlarbilgibankasi.anayasa.gov.tr`, `kararlar.uyusmazlik.gov.tr`, `www.sayistay.gov.tr`, `hudoc.echr.coe.int`, KİK, Rekabet, KVKK, BDDK, BTK, EPDK, GİB, HSK, KDK, Reklam Kurulu, Sigorta Tahkim, SPK, TBB) salt okunur HTTPS sorguları gönderir.
2. **Sıfır Ara Sunucu (Yerel Çalışma):** Tüm sorgular doğrudan bilgisayarınızdan ilgili resmî kuruma gider; hiçbir JurisAtlas sunucusu sorularınızı veya indirdiğiniz karar metinlerini görmez.
3. **Opsiyonel Semantik Arama:** Yerel gömme veya OpenRouter tabanlı semantik arama modülü (`semantic_search`) **varsayılan olarak kapalıdır**; yalnızca kullanıcı açıkça yapılandırırsa etkinleşir.
4. **Açık Kaynak Denetimi:** Çalıştırmadan önce tüm betikleri doğrudan inceleyebilirsiniz: [`install.ps1`](install.ps1), [`install.sh`](install.sh), [`setup_helper.py`](setup_helper.py), [`mcp_server_main.py`](mcp_server_main.py).

---

## Tek Tıkla Temiz Kaldırma

- **Claude Desktop (`.mcpb`):** *Ayarlar → Eklentiler → JurisAtlas Türkiye → Kaldır*.
- **Görsel Arayüz / Komut Satırı:** `setup_helper.py --gui` üzerinden **Tek Tıkla Kaldır** veya `setup_helper.py --uninstall`.
- Kaldırma işlemi her düzenlediği dosyadan önce zaman damgalı yedek alır ve yalnızca `tr-legal-mcp` (ve varsa eski `yargi-ve-mevzuat-mcp` / `yargi-mcp`) kayıtlarını siler.

---

## Hukuki Uyarı / Legal Notice

> [!IMPORTANT]
> **Yalnızca Araştırma Yardımcısıdır — Hukuki Mütalaa Değildir**
>
> JurisAtlas Türkiye (`tr-legal-mcp`) bir hukuki araştırma ve atıf doğrulama aracıdır. Avukatlık hizmeti veya hukuki danışmanlık yerine geçmez. Dava dilekçelerinde, sözleşmelerde veya resmî mütalaalarda kullanmadan önce mevzuat ve yargı kararlarını birincil resmî kaynaklardan (Resmî Gazete, UYAP Mevzuat, ilgili mahkeme karar metni) doğrulamanız gerekir.

---

## Güvenlik Açığı Bildirimi / Reporting a Vulnerability

- **Lütfen güvenlik açıklarını herkese açık GitHub Issues üzerinden bildirmeyin.**
- **Özel bildirim:** GitHub deposundaki **Security → Advisories → Report a vulnerability** sekmesini kullanın (`https://github.com/jurisatlas/tr-legal-mcp/security/advisories/new`).
- **Yanıt hedefi:** Geçerli güvenlik bildirimlerini **72 saat** içinde doğrulamayı ve en kısa sürede yama yayınlamayı hedefliyoruz.
