---
name: tr-legal-mcp-skill
description: Official Türkiye (TR) legislation (UYAP Mevzuat & Resmi Gazete), 3-tier Turkish court case law, and 13 regulatory authority decision research skill (24 modules, 58 read-only tools).
version: 2.0.1
author: JurisAtlas
license: MIT
---

# Türkiye Legal Research, 3-Tier Case Law & Regulatory Skill (`tr-legal-mcp`)

Use this skill whenever the user asks a Turkish legal question, drafts a Turkish petition (*dilekçe*), contract, or legal opinion (*mütalaa*), or researches statutes, court precedent, or regulatory decisions in **Türkiye (TR)**.

## Verification & Research Rules

1. **Zero Fabricated Citations (Dürüst Atıf Kuralı):** Never fabricate a Turkish statute article (*Kanun / Yönetmelik / CBK / Tebliğ*) or court case number (*Esas / Karar No*). Always verify via `mevzuat_ara`, `mevzuat_madde_agaci`, `mevzuat_madde_getir`, `resmi_gazete_ara`, `ictihat_ara`, `search_bedesten_unified`, `search_anayasa_unified`, `search_emsal_detailed_decisions`, or the relevant regulatory tool before citing (e.g., `6098 sayılı TBK m. 344`, `Yargıtay HGK, E. 2023/123, K. 2024/456`, `AYM B. No: 2020/12345`).
2. **Token-Efficient Legislation Retrieval:** Use `mevzuat_ara` to locate the `mevzuat_id`, inspect structure with `mevzuat_madde_agaci`, and pull only the exact article via `mevzuat_madde_getir` instead of downloading an entire code when only specific articles are needed.
3. **3-Tier Turkish Judicial Coverage:**
   - **Tier 1 — First Instance (İlk Derece Mahkemeleri):** Asliye Hukuk, Sulh Hukuk, Asliye Ticaret, İş, Aile, Tüketici, İcra, Asliye Ceza, Ağır Ceza, İdare ve Vergi Mahkemeleri (`search_emsal_detailed_decisions`, `ictihat_ara`, `search_bedesten_unified`).
   - **Tier 2 — Regional Appellate (İstinaf):** Bölge Adliye Mahkemeleri (BAM — Hukuk & Ceza Daireleri) ve Bölge İdare Mahkemeleri (BİM) (`ictihat_ara`, `search_bedesten_unified`, `search_emsal_detailed_decisions`).
   - **Tier 3 — Supreme & Constitutional (Yüksek Yargı):** Anayasa Mahkemesi — Norm Denetimi & Bireysel Başvuru (`search_anayasa_unified`), Yargıtay (`ictihat_ara`, `search_bedesten_unified`), Danıştay (`ictihat_ara`, `search_bedesten_unified`), Uyuşmazlık Mahkemesi (`search_uyusmazlik_decisions`), Sayıştay (`search_sayistay_unified`), and AİHM / ECtHR HUDOC (`aihm_ictihat_ara`).
4. **13 Turkish Regulatory & Supervisory Authorities:** Query the dedicated official tools whenever compliance, administrative sanctions, or sectoral precedents are involved: **KİK/EKAP**, **Rekabet Kurumu**, **KVKK**, **BDDK**, **BTK**, **EPDK**, **GİB Özelge**, **HSK**, **KDK (Ombudsman)**, **Reklam Kurulu**, **Sigorta Tahkim Komisyonu**, **SPK**, and **TBB Disiplin Kurulu**.
5. **Citation Chains & Full Text:** Read the full text of leading decisions (`ictihat_getir`, `get_bedesten_document_markdown`, `get_anayasa_document_unified`) and trace internal precedent citations via `karar_atif_zinciri` when building strong arguments.
6. **Legal Disclaimer:** Remind the user that outputs are a read-only legal research aid and should be confirmed against primary official records before filing.
