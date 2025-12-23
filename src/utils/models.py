"""Data models for Velox Trade."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class ConfidenceLevel(str, Enum):
    """Classification confidence levels."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class LineItem(BaseModel):
    """Represents a single line item from an invoice."""
    product_description: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    total_price: Optional[float] = None
    origin_country: Optional[str] = None
    raw_text: Optional[str] = None

class HSCodeCandidate(BaseModel):
    """HS Code classification candidate."""
    hs_code: str = Field(..., description="10-digit Uzbek HS Code")
    description_en: Optional[str] = None
    description_ru: Optional[str] = None
    duty_rate_percent: Optional[float] = None
    vat_rate_percent: Optional[float] = None
    cis_free_trade: bool = False
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    confidence: ConfidenceLevel
    reasoning: Optional[str] = None

class ClassificationResult(BaseModel):
    """Result of HS Code classification for a line item."""
    line_item: LineItem
    top_candidate: HSCodeCandidate
    all_candidates: List[HSCodeCandidate]
    processing_time_seconds: float
    needs_human_review: bool = False

class Invoice(BaseModel):
    """Represents a commercial invoice."""
    invoice_id: str
    invoice_number: Optional[str] = None
    invoice_date: Optional[datetime] = None
    supplier: Optional[str] = None
    buyer: Optional[str] = None
    origin_country: Optional[str] = None
    line_items: List[LineItem] = []
    total_value: Optional[float] = None
    currency: Optional[str] = None
    raw_file_path: Optional[str] = None

class TariffRecord(BaseModel):
    """Uzbek National Tariff record."""
    hs_code: str
    parent_hs: Optional[str] = None
    description_en: str
    description_ru: Optional[str] = None
    description_uz: Optional[str] = None
    duty_rate_percent: float = 0.0
    vat_rate_percent: float = 12.0
    excise_rate_percent: float = 0.0
    measurement_unit: Optional[str] = None
    prohibited: bool = False
    restricted: bool = False
    cis_free_trade: bool = False
    eurasian_union: bool = False
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    source_url: Optional[str] = None
    last_updated: datetime = Field(default_factory=datetime.now)
