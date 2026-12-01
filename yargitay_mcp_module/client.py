# yargitay_mcp_module/client.py

import asyncio
import html
import io
import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup
from markitdown import MarkItDown

from .models import (
    YargitayApiDecisionEntry,
    YargitayApiResponseInnerData,
    YargitayApiSearchResponse,
    YargitayDetailedSearchRequest,
    YargitayDocumentMarkdown,
)

logger = logging.getLogger(__name__)
if not logger.hasHandlers():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


def _normalize_turkish_key(text: str) -> str:
    """Case-insensitive Turkish normalization for chamber name matching."""
    folded = (
        text.replace("İ", "i")
        .replace("I", "ı")
        .replace("Ş", "ş")
        .replace("Ğ", "ğ")
        .replace("Ü", "ü")
        .replace("Ö", "ö")
        .replace("Ç", "ç")
        .lower()
    )
    return re.sub(r"\s+", " ", folded).strip()


def _normalize_iso_date(raw: Optional[str]) -> Optional[str]:
    """Convert DD.MM.YYYY or YYYY-MM-DD strings into YYYY-MM-DD expected by /api/kararlar."""
    if not raw:
        return None
    s = raw.strip()
    if not s:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    m = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", s)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return f"{year:04d}-{month:02d}-{day:02d}"
    return None


def _parse_optional_int(raw: Optional[str]) -> Optional[int]:
    if not raw:
        return None
    s = str(raw).strip()
    return int(s) if s.isdigit() else None


def _clean_snippet(raw_snippet: Optional[str]) -> Optional[str]:
    if not raw_snippet:
        return None
    cleaned = re.sub(r"</?em>", "", raw_snippet)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = html.unescape(cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:400] if cleaned else None


class YargitayOfficialApiClient:
    """
    Official REST API client for the renewed Yargitay decision search platform.
    Backend API: https://karararama-services.yargitay.gov.tr
    Public Web:  https://karararama.yargitay.gov.tr
    """

    BASE_URL = "https://karararama-services.yargitay.gov.tr"
    PORTAL_BASE_URL = "https://karararama.yargitay.gov.tr"
    SEARCH_ENDPOINT = "/api/kararlar"
    DOCUMENT_ENDPOINT = "/api/kararlar/karar"
    INDEX_STATS_ENDPOINT = "/api/kararlar/index-stats"
    CHAMBERS_ENDPOINT = "/api/daireler/all"

    def __init__(self, request_timeout: float = 45.0):
        self.http_client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
                "Origin": self.PORTAL_BASE_URL,
                "Referer": f"{self.PORTAL_BASE_URL}/",
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
            },
            timeout=request_timeout,
            verify=False,
        )
        self._chambers_cache: Optional[Dict[str, str]] = None

    async def get_index_stats(self) -> Dict[str, Any]:
        """Return total indexed decision count from /api/kararlar/index-stats."""
        response = await self.http_client.get(self.INDEX_STATS_ENDPOINT)
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, dict) else {}

    async def get_chambers_map(self) -> Dict[str, str]:
        """Fetch and cache normalized chamber title -> UUID mapping from /api/daireler/all."""
        if self._chambers_cache is not None:
            return self._chambers_cache
        response = await self.http_client.get(self.CHAMBERS_ENDPOINT)
        response.raise_for_status()
        raw_list = response.json()
        mapping: Dict[str, str] = {}
        if isinstance(raw_list, list):
            for entry in raw_list:
                if isinstance(entry, dict) and entry.get("id") and entry.get("title"):
                    mapping[_normalize_turkish_key(str(entry["title"]))] = str(entry["id"])
        self._chambers_cache = mapping
        return mapping

    async def _resolve_daire_ids(self, chamber_name: Optional[str]) -> List[str]:
        if not chamber_name:
            return []
        cleaned = chamber_name.strip()
        if not cleaned or cleaned.upper() == "ALL":
            return []
        # If caller already supplied a UUID directly
        if re.fullmatch(r"[0-9a-fA-F-]{36}", cleaned):
            return [cleaned]
        chambers = await self.get_chambers_map()
        norm = _normalize_turkish_key(cleaned)
        if norm in chambers:
            return [chambers[norm]]
        # Fallback substring match if unambiguous
        matches = [cid for title, cid in chambers.items() if norm in title]
        return matches[:3]

    async def search_detailed_decisions(
        self,
        search_params: YargitayDetailedSearchRequest,
    ) -> YargitayApiSearchResponse:
        """
        Search Yargitay's official 9.96M+ decision index via GET /api/kararlar.
        """
        params: List[tuple[str, Any]] = [
            ("page", max(0, search_params.pageNumber - 1)),
            ("size", max(1, min(50, search_params.pageSize))),
        ]

        search_text = (search_params.arananKelime or "").strip()
        if search_text:
            params.append(("searchText", search_text))

        sort_order = (search_params.sortOrder or "tarih_desc").strip()
        if sort_order and sort_order != "relevance":
            params.append(("sortOrder", sort_order))

        daire_ids = await self._resolve_daire_ids(search_params.birimYrgKurulDaire)
        for cid in daire_ids:
            params.append(("daireIds", cid))

        esas_yil = _parse_optional_int(search_params.esasYil)
        if esas_yil is not None:
            params.append(("esasYilMin", esas_yil))
            params.append(("esasYilMax", esas_yil))

        esas_min = _parse_optional_int(search_params.esasIlkSiraNo)
        esas_max = _parse_optional_int(search_params.esasSonSiraNo)
        if esas_min is not None:
            params.append(("esasSiraMin", esas_min))
        if esas_max is not None:
            params.append(("esasSiraMax", esas_max))

        karar_yil = _parse_optional_int(search_params.kararYil)
        if karar_yil is not None:
            params.append(("kararYilMin", karar_yil))
            params.append(("kararYilMax", karar_yil))

        karar_min = _parse_optional_int(search_params.kararIlkSiraNo)
        karar_max = _parse_optional_int(search_params.kararSonSiraNo)
        if karar_min is not None:
            params.append(("kararSiraMin", karar_min))
        if karar_max is not None:
            params.append(("kararSiraMax", karar_max))

        start_iso = _normalize_iso_date(search_params.baslangicTarihi)
        end_iso = _normalize_iso_date(search_params.bitisTarihi)
        if start_iso:
            params.append(("kararTarihiMin", start_iso))
        if end_iso:
            params.append(("kararTarihiMax", end_iso))

        logger.info("YargitayOfficialApiClient: GET %s params=%s", self.SEARCH_ENDPOINT, params)
        response = await self.http_client.get(self.SEARCH_ENDPOINT, params=params)
        response.raise_for_status()
        payload = response.json()

        if not isinstance(payload, dict):
            return YargitayApiSearchResponse(data=YargitayApiResponseInnerData())

        raw_items = payload.get("content") or []
        total_elements = int(payload.get("totalElements") or 0)
        entries: List[YargitayApiDecisionEntry] = []

        for item in raw_items:
            if not isinstance(item, dict) or not item.get("id"):
                continue
            item_id = str(item["id"])
            dosya_yil = item.get("dosyaYil")
            dosya_sira = item.get("dosyaSira")
            karar_yil_val = item.get("kararYil")
            karar_sira_val = item.get("kararSira")
            esas_no = f"{dosya_yil}/{dosya_sira}" if dosya_yil and dosya_sira else None
            karar_no = f"{karar_yil_val}/{karar_sira_val}" if karar_yil_val and karar_sira_val else None

            entries.append(
                YargitayApiDecisionEntry(
                    id=item_id,
                    daire=item.get("daireAdi"),
                    esasNo=esas_no,
                    kararNo=karar_no,
                    kararTarihi=item.get("kararTarihi"),
                    mahkemeAdi=item.get("mahkemeAdi"),
                    ilTitle=item.get("ilTitle"),
                    ustKararTuru=item.get("ustKararTuruTitle"),
                    davaTuru=item.get("davaTuruTitle"),
                    snippet=_clean_snippet(item.get("snippet")),
                    document_url=f"{self.PORTAL_BASE_URL}/kararlar/{quote(item_id, safe='')}",
                )
            )

        return YargitayApiSearchResponse(
            data=YargitayApiResponseInnerData(
                data=entries,
                recordsTotal=total_elements,
                recordsFiltered=total_elements,
            )
        )

    def _convert_html_to_markdown(self, html_from_api_data_field: str) -> Optional[str]:
        """Convert kvtcontent HTML from /api/kararlar/karar/{id} into clean Markdown."""
        if not html_from_api_data_field:
            return None

        processed_html = html.unescape(html_from_api_data_field)
        processed_html = processed_html.replace('\\"', '"')
        processed_html = processed_html.replace("\\r\\n", "\n")
        processed_html = processed_html.replace("\\n", "\n")
        processed_html = processed_html.replace("\\t", "\t")

        try:
            html_stream = io.BytesIO(processed_html.encode("utf-8"))
            md_converter = MarkItDown()
            conversion_result = md_converter.convert(html_stream)
            if conversion_result and conversion_result.text_content:
                return conversion_result.text_content
        except Exception as e:
            logger.warning("MarkItDown conversion failed, falling back to BeautifulSoup: %s", e)

        try:
            soup = BeautifulSoup(processed_html, "html.parser")
            return soup.get_text("\n", strip=True)
        except Exception as e:
            logger.error("Fallback HTML text extraction failed: %s", e)
            return None

    async def get_decision_document_as_markdown(self, id: str) -> YargitayDocumentMarkdown:
        """Retrieve a Yargitay decision by UUID via GET /api/kararlar/karar/{id}."""
        clean_id = id.strip()
        api_path = f"{self.DOCUMENT_ENDPOINT}/{quote(clean_id, safe='')}"
        source_url = f"{self.PORTAL_BASE_URL}/kararlar/{quote(clean_id, safe='')}"
        logger.info("YargitayOfficialApiClient: Fetching decision document (ID: %s)", clean_id)

        response = await self.http_client.get(api_path)
        response.raise_for_status()
        payload = response.json()

        if not isinstance(payload, dict):
            raise ValueError("Unexpected non-JSON-object response from Yargitay decision endpoint.")

        html_content = payload.get("kvtcontent") or payload.get("data")
        if not isinstance(html_content, str) or not html_content.strip():
            raise ValueError(f"Decision text ('kvtcontent') not found in response for ID: {clean_id}")

        markdown_content = await asyncio.to_thread(self._convert_html_to_markdown, html_content)

        dosya_yil = payload.get("dosyaYil")
        dosya_sira = payload.get("dosyaSira")
        karar_yil = payload.get("kararYil")
        karar_sira = payload.get("kararSira")

        return YargitayDocumentMarkdown(
            id=clean_id,
            markdown_content=markdown_content,
            source_url=source_url,
            daire=payload.get("daireAdi"),
            esasNo=f"{dosya_yil}/{dosya_sira}" if dosya_yil and dosya_sira else None,
            kararNo=f"{karar_yil}/{karar_sira}" if karar_yil and karar_sira else None,
            kararTarihi=payload.get("kararTarihi"),
            mahkemeAdi=payload.get("mahkemeAdi"),
            ustKararTuru=payload.get("ustKararTuruTitle"),
            davaTuru=payload.get("davaTuruTitle"),
        )

    async def close_client_session(self):
        """Close the HTTPX async client session."""
        await self.http_client.aclose()
        logger.info("YargitayOfficialApiClient: HTTP client session closed.")
