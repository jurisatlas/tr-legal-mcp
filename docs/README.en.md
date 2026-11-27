# JurisAtlas Türkiye (`tr-legal-mcp`) — Turkish Law, Case Law & Legislation MCP Server

> [Türkçe Dokümantasyon (Ana Sayfa)](../README.md) · [Security & Privacy](../SECURITY.md) · [JurisAtlas Organization (43 Jurisdictions)](https://github.com/jurisatlas)

**Connect your AI assistant (Claude Desktop, Cursor, VS Code, Google Antigravity, Windsurf, LM Studio, Codex CLI, and more) directly to Türkiye's official courts, UYAP Legislation, the Official Gazette (Resmî Gazete), and 13 Turkish regulatory & supervisory authorities.**

Instead of hallucinating Turkish statute numbers or Yargıtay citations, your AI queries **24 official Turkish legal and regulatory sources (58 read-only MCP tools)** in real time.

---

> [!IMPORTANT]
> ### Will This Harm My Computer? — Trust & Privacy Summary
>
> - **100% Read-Only:** Only performs read-only HTTPS queries against public Turkish government legislation and judicial portals.
> - **Never Touches Your Personal Files:** Never reads, indexes, uploads, or alters Word/PDF pleadings, matter folders, Desktop/Documents files, or cloud drives.
> - **Runs Locally on Your Machine:** Zero JurisAtlas cloud intermediaries, zero telemetry, zero mandatory API keys, zero subscription (**100% Free & Open Source under MIT**).
> - **Safe Config Writes & Timestamped Backups:** Creates an automatic timestamped backup (`*.bak.YYYYMMDD-HHMMSS`) before modifying any AI client config file, uses atomic writes, and never overwrites unreadable files.
> - **1-Click Uninstall:** Cleanly removes `tr-legal-mcp` from all configured AI apps without touching your other MCP tools. See [`SECURITY.md`](../SECURITY.md).

---

## 3-Step Easy Install (No Coding Required)

### Option A — 1-File Auto-Downloading Installer (All AI Apps — No ZIP Extraction Needed!)

Download just **one single installer file** for your OS and double-click it. It automatically fetches the latest files from GitHub in the background into a persistent local folder and configures your installed AI assistants:

- **Windows:** 👉 [**Download `Click_Here_To_Install_Windows.bat`**](https://github.com/jurisatlas/tr-legal-mcp/releases/latest/download/Click_Here_To_Install_Windows.bat) *(optional [Full ZIP archive](https://github.com/jurisatlas/tr-legal-mcp/archive/refs/heads/main.zip))*
- **macOS:** 👉 [**Download `Click_Here_To_Install_Mac.command`**](https://github.com/jurisatlas/tr-legal-mcp/releases/latest/download/Click_Here_To_Install_Mac.command) *(right-click → **Open**; optional [Full ZIP archive](https://github.com/jurisatlas/tr-legal-mcp/archive/refs/heads/main.zip))*
- Completely quit and reopen your AI assistant when setup completes.

### Option B — Claude Desktop 1-Click Extension (`.mcpb`)

1. Download **`tr-legal-mcp.mcpb`** from the **[Latest Release](https://github.com/jurisatlas/tr-legal-mcp/releases/latest)**.
2. Open **Claude Desktop → Settings → Extensions** and drag or double-click `tr-legal-mcp.mcpb`.
3. Click **Install**, then completely quit and reopen Claude Desktop.

### Option C — Connect Directly via MCP Link / JSON

If you prefer connecting directly in Cursor, VS Code, Claude Desktop, Windsurf, LM Studio, or Codex CLI without running an installer, use the 1-click links on [`jurisatlas.github.io`](https://jurisatlas.github.io) or paste the `uvx` JSON snippet in the **Developer & Law-Firm IT Reference** section below (works directly from the GitHub archive URL — no Git required).

<details>
<summary><strong>Windows SmartScreen or macOS Gatekeeper first-run popup?</strong></summary>

Free community open-source scripts without a commercial code-signing certificate trigger a standard OS first-run check:
- **Windows:** Click **"More info"** → **"Run anyway"**.
- **macOS:** Right-click the file → **"Open"** (on macOS 15+, approve via *System Settings → Privacy & Security → Open Anyway*).
- **Zero-popup alternative for Claude Desktop:** Use **Option B (`tr-legal-mcp.mcpb`)** above.

</details>

<details>
<summary><strong>1-Click Uninstall</strong></summary>

- **Claude Desktop (`.mcpb`):** *Settings → Extensions → JurisAtlas Türkiye → Uninstall*.
- **Setup GUI:** Run `setup_helper.py --gui` and click **Uninstall**.
- **Command Line:** Run `setup_helper.py --uninstall` (creates timestamped backups and removes only JurisAtlas Türkiye entries). To also remove the isolated runtime folder, delete `%LOCALAPPDATA%\JurisAtlas\tr-legal-mcp` (Windows) or `~/.jurisatlas/tr-legal-mcp` (macOS/Linux).

</details>

---

## First 60 Seconds — 3 Ready-to-Copy Turkish Legal Prompts

1. **Court of Cassation (Yargıtay) & Turkish Code of Obligations (TBK Art. 344 — Rent Determination):**
   > `6098 sayılı Türk Borçlar Kanunu madde 344 kapsamındaki kira tespit davalarına ilişkin güncel Yargıtay Hukuk Genel Kurulu ve 3. Hukuk Dairesi emsal kararlarını bul, esas ve karar numaralarıyla özetle.`

2. **Constitutional Court (AYM) Individual Applications & Council of State (Danıştay):**
   > `Anayasa Mahkemesi bireysel başvuru kararlarında makul sürede yargılanma hakkı ihlali ölçütlerini ve güncel Danıştay idari yargı içtihatlarını karşılaştırmalı olarak listele.`

3. **Data Protection Authority (KVKK) Board Decisions & Legislation:**
   > `6698 sayılı KVKK kapsamında açık rıza ve veri ihlali bildirimine ilişkin güncel KVKK Kurul kararları ile ilgili yürürlükteki mevzuat maddelerini getir.`

---

## Coverage: 3-Tier Turkish Court Hierarchy & 24 Official Institutions

### 3-Tier Turkish Judicial Hierarchy

| Judicial Tier | Courts Covered | Official Sources |
| :--- | :--- | :--- |
| **Tier 1 — First Instance** | Civil, Commercial, Labor, Family, Consumer, Enforcement, Criminal, Heavy Penal, Administrative & Tax Courts (*Asliye/Sulh/Ağır Ceza/İdare/Vergi Mahkemeleri*) | UYAP Emsal (`emsal.uyap.gov.tr`), UYAP Bedesten (`bedesten.adalet.gov.tr`) |
| **Tier 2 — Regional Appellate (*İstinaf*)** | Regional Courts of Justice (**BAM**) & Regional Administrative Courts (**BİM**) | UYAP Bedesten Unified Case Law & UYAP Emsal |
| **Tier 3 — Supreme & Constitutional** | **Constitutional Court (AYM)** (Norm Review & Individual Application), **Court of Cassation (Yargıtay)**, **Council of State (Danıştay)**, **Court of Jurisdictional Disputes (Uyuşmazlık)**, **Court of Accounts (Sayıştay)**, and **ECtHR (AİHM / HUDOC)** | Official Yargıtay, Danıştay, AYM, Uyuşmazlık, Sayıştay, and HUDOC APIs |

### All 24 Integrated Modules (58 Tools: 55 Core + 3 Optional Semantic Search)

- **Courts & Case Law (8):** `yargitay_mcp_module`, `danistay_mcp_module`, `anayasa_mcp_module`, `emsal_mcp_module`, `bedesten_mcp_module`, `uyusmazlik_mcp_module`, `sayistay_mcp_module`, `aihm_mcp_module`
- **Legislation & Official Gazette (2):** `mevzuat_mcp_module` (`mevzuat.gov.tr` / Bedesten legislation article tree & article retrieval), `resmigazete_mcp_module` (`resmigazete.gov.tr`)
- **Regulatory & Supervisory Bodies (13):** `kik_mcp_module` (Public Procurement / EKAP), `rekabet_mcp_module` (Competition Authority), `kvkk_mcp_module` (Data Protection), `bddk_mcp_module` (Banking), `btk_mcp_module` (Telecom/IT), `epdk_mcp_module` (Energy), `gib_mcp_module` (Tax Rulings / Özelge), `hsk_mcp_module` (Council of Judges and Prosecutors), `kdk_mcp_module` (Ombudsman), `reklam_mcp_module` (Advertising Board), `sigorta_tahkim_mcp_module` (Insurance Arbitration), `spk_mcp_module` (Capital Markets Board), `tbb_mcp_module` (Union of Turkish Bar Associations Disciplinary Board)
- **Semantic Search (1):** `semantic_search` (optional local or OpenRouter embeddings)

Plus **4 native Turkish legal `@app.prompt` templates** (`turk_hukuku_ictihat_ve_mevzuat_arastirmasi`, `dilekce_atif_dogrulama`, `turk_yargi_hiyerarsisi_haritasi`, `duzenleyici_kurum_uyum_kontrolu`).

---

## Legal Notice

JurisAtlas Türkiye (`tr-legal-mcp`) is a legal research and citation verification aid only. It does **not** constitute legal advice and must not replace independent verification against official Turkish government gazettes and primary court records.

---

## Developer & Law-Firm IT Reference

<details>
<summary><strong>CLI Installers, <code>uvx</code> Config, Backward Compatibility & Testing</strong></summary>

### One-Line CLI Bootstrap

- **Windows (PowerShell):**
  ```powershell
  irm https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.ps1 | iex
  ```
- **macOS / Linux:**
  ```bash
  curl -fsSL https://raw.githubusercontent.com/jurisatlas/tr-legal-mcp/main/install.sh | bash
  ```

### Direct `uvx` MCP Configuration (No Git Required)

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

- **Backward-Compatible Entrypoint:** Both `tr-legal-mcp` and legacy `yargi-mcp` console scripts are preserved in `pyproject.toml`.
- **Supported Clients Auto-Configured by `setup_helper.py`:** Claude Desktop (Classic & MSIX), Claude Code, Google Antigravity, Gemini CLI, VS Code (`Code/User/mcp.json` using `"servers"` + `"type": "stdio"`, plus Cline & Roo Code), Cursor, Windsurf, OpenAI Codex CLI (`~/.codex/config.toml`), LM Studio, Continue.dev, OpenCode, Kimi Code, and Hermes Agent.
- **Test & Build `.mcpb`:**
  ```bash
  uv run --extra dev pytest -v
  python scripts/build_mcpb.py
  ```

</details>
