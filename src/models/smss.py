from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from src.models.constants import ProvenanceType, ScoreFieldName, SourceType


class ScoreInput(BaseModel):
    score: float = Field(ge=0, le=100)
    provenance: ProvenanceType | None = None
    source: SourceType | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SellerScoringInput(BaseModel):
    seller_id: str

    # Identity scores from BE
    tax_id_score: ScoreInput | None = None
    legal_name_score: ScoreInput | None = None
    business_type_score: ScoreInput | None = None
    location_score: ScoreInput | None = None
    description_score: ScoreInput | None = None
    logo_score: ScoreInput | None = None

    # Product scores from BE (reserved / optional)
    main_products_score: ScoreInput | None = None
    hs_code_score: ScoreInput | None = None
    category_score: ScoreInput | None = None
    product_images_score: ScoreInput | None = None
    unspsc_score: ScoreInput | None = None

    # Trade readiness scores from BE
    moq_range_score: ScoreInput | None = None
    lead_time_score: ScoreInput | None = None
    markets_served_score: ScoreInput | None = None
    capability_oem_odm_score: ScoreInput | None = None
    payment_terms_score: ScoreInput | None = None
    incoterms_score: ScoreInput | None = None

    # Trust / evidence scores from BE
    business_verified_score: ScoreInput | None = None
    response_rate_score: ScoreInput | None = None
    factory_photos_score: ScoreInput | None = None
    certifications_score: ScoreInput | None = None
    website_verified_score: ScoreInput | None = None
    transaction_history_score: ScoreInput | None = None


_DIMENSION_SCORE_FIELD_NAMES = tuple(field.value for field in ScoreFieldName)


class SellerScore(BaseModel):
    seller_id: str

    identity_score: float
    product_score: float
    trade_score: float
    trust_score: float
    overall_score: float

    score_version: str
    calculated_at: datetime

    @field_validator(*_DIMENSION_SCORE_FIELD_NAMES)
    @classmethod
    def clamp_scores(cls, value: float) -> float:
        return max(0.0, min(100.0, value))
