# yargitay_mcp_module/models.py

from pydantic import BaseModel, Field, HttpUrl, ConfigDict
from typing import List, Optional, Literal

# Yargıtay Chamber/Board Options
YargitayBirimEnum = Literal[
    "ALL",  # "ALL" for all chambers
    # Hukuk (Civil) Chambers
    "Hukuk Genel Kurulu",
    "1. Hukuk Dairesi", "2. Hukuk Dairesi", "3. Hukuk Dairesi", "4. Hukuk Dairesi",
    "5. Hukuk Dairesi", "6. Hukuk Dairesi", "7. Hukuk Dairesi", "8. Hukuk Dairesi",
    "9. Hukuk Dairesi", "10. Hukuk Dairesi", "11. Hukuk Dairesi", "12. Hukuk Dairesi",
    "13. Hukuk Dairesi", "14. Hukuk Dairesi", "15. Hukuk Dairesi", "16. Hukuk Dairesi",
    "17. Hukuk Dairesi", "18. Hukuk Dairesi", "19. Hukuk Dairesi", "20. Hukuk Dairesi",
    "21. Hukuk Dairesi", "22. Hukuk Dairesi", "23. Hukuk Dairesi",
    "Hukuk Daireleri Başkanlar Kurulu",
    # Ceza (Criminal) Chambers
    "Ceza Genel Kurulu",
    "1. Ceza Dairesi", "2. Ceza Dairesi", "3. Ceza Dairesi", "4. Ceza Dairesi",
    "5. Ceza Dairesi", "6. Ceza Dairesi", "7. Ceza Dairesi", "8. Ceza Dairesi",
    "9. Ceza Dairesi", "10. Ceza Dairesi", "11. Ceza Dairesi", "12. Ceza Dairesi",
    "13. Ceza Dairesi", "14. Ceza Dairesi", "15. Ceza Dairesi", "16. Ceza Dairesi",
    "17. Ceza Dairesi", "18. Ceza Dairesi", "19. Ceza Dairesi", "20. Ceza Dairesi",
    "21. Ceza Dairesi", "22. Ceza Dairesi", "23. Ceza Dairesi",
    "Ceza Daireleri Başkanlar Kurulu",
    # General Assembly
    "Büyük Genel Kurulu"
]


class YargitayDetailedSearchRequest(BaseModel):
    """
    Search request model for Yargitay's official REST API
    (https://karararama-services.yargitay.gov.tr/api/kararlar).
    """
    arananKelime: Optional[str] = Field("", description="Turkish search keywords (min 3 chars if no filters)")
    birimYrgKurulDaire: Optional[str] = Field("ALL", description="Chamber (ALL or specific chamber name)")

    esasYil: Optional[str] = Field("", description="Case year (YYYY)")
    esasIlkSiraNo: Optional[str] = Field("", description="Start case no")
    esasSonSiraNo: Optional[str] = Field("", description="End case no")

    kararYil: Optional[str] = Field("", description="Decision year (YYYY)")
    kararIlkSiraNo: Optional[str] = Field("", description="Start decision no")
    kararSonSiraNo: Optional[str] = Field("", description="End decision no")

    baslangicTarihi: Optional[str] = Field("", description="Start decision date (YYYY-MM-DD or DD.MM.YYYY)")
    bitisTarihi: Optional[str] = Field("", description="End decision date (YYYY-MM-DD or DD.MM.YYYY)")

    sortOrder: Optional[str] = Field("tarih_desc", description="Sort order: 'tarih_desc' (newest first) or 'relevance'")
    pageSize: int = Field(10, ge=1, le=50, description="Results per page (1-50)")
    pageNumber: int = Field(1, ge=1, description="Page number (1-indexed)")


class YargitayApiDecisionEntry(BaseModel):
    """Model for an individual decision entry from the Yargitay official REST API."""
    id: str
    daire: Optional[str] = Field(None, description="Chamber")
    esasNo: Optional[str] = Field(None, alias="esasNo", description="Case no")
    kararNo: Optional[str] = Field(None, alias="kararNo", description="Decision no")
    kararTarihi: Optional[str] = Field(None, alias="kararTarihi", description="Decision date")
    mahkemeAdi: Optional[str] = Field(None, description="First-instance / lower court name")
    ilTitle: Optional[str] = Field(None, description="Province")
    ustKararTuru: Optional[str] = Field(None, description="Outcome type (e.g. BOZMA, ONAMA)")
    davaTuru: Optional[str] = Field(None, description="Case subject / type")
    snippet: Optional[str] = Field(None, description="Highlighted search excerpt")
    document_url: Optional[HttpUrl] = Field(None, description="Official decision page URL")

    model_config = ConfigDict(populate_by_name=True)


class YargitayApiResponseInnerData(BaseModel):
    """Model for the inner 'data' object in the Yargitay API search response."""
    data: List[YargitayApiDecisionEntry] = Field(default_factory=list)
    recordsTotal: int = Field(default=0)
    recordsFiltered: int = Field(default=0)


class YargitayApiSearchResponse(BaseModel):
    """Model for the complete search response from the Yargitay API."""
    data: Optional[YargitayApiResponseInnerData] = Field(default_factory=lambda: YargitayApiResponseInnerData())


class YargitayDocumentMarkdown(BaseModel):
    """Model for a Yargitay decision document converted to clean Markdown."""
    id: str = Field(..., description="Decision UUID")
    markdown_content: Optional[str] = Field(None, description="Decision full text in Markdown")
    source_url: HttpUrl = Field(..., description="Official decision URL on karararama.yargitay.gov.tr")
    daire: Optional[str] = Field(None, description="Chamber")
    esasNo: Optional[str] = Field(None, description="Case no")
    kararNo: Optional[str] = Field(None, description="Decision no")
    kararTarihi: Optional[str] = Field(None, description="Decision date")
    mahkemeAdi: Optional[str] = Field(None, description="Lower court name")
    ustKararTuru: Optional[str] = Field(None, description="Outcome type (BOZMA, ONAMA, etc.)")
    davaTuru: Optional[str] = Field(None, description="Case subject / type")


class CleanYargitayDecisionEntry(BaseModel):
    """Clean decision entry optimized for MCP tool responses."""
    id: str
    daire: Optional[str] = Field(None, description="Chamber")
    esasNo: Optional[str] = Field(None, description="Case no")
    kararNo: Optional[str] = Field(None, description="Decision no")
    kararTarihi: Optional[str] = Field(None, description="Decision date")
    mahkemeAdi: Optional[str] = Field(None, description="Lower court name")
    ustKararTuru: Optional[str] = Field(None, description="Outcome type (BOZMA, ONAMA, etc.)")
    davaTuru: Optional[str] = Field(None, description="Case subject / type")
    snippet: Optional[str] = Field(None, description="Matching excerpt")
    document_url: Optional[HttpUrl] = Field(None, description="Official decision URL")


class CompactYargitaySearchResult(BaseModel):
    """Compact search result model returned by the Yargitay official search MCP tool."""
    decisions: List[CleanYargitayDecisionEntry]
    total_records: int
    requested_page: int
    page_size: int
