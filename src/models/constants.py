from enum import StrEnum


class ScoreFieldName(StrEnum):
    IDENTITY_SCORE = "identity_score"
    PRODUCT_SCORE = "product_score"
    TRADE_SCORE = "trade_score"
    TRUST_SCORE = "trust_score"
    OVERALL_SCORE = "overall_score"


class ProvenanceType(StrEnum):
    CRAWL_EXTERNAL = "CRAWL_EXTERNAL"
    CRAWL_INTERNAL = "CRAWL_INTERNAL"
    OCR_EXTRACTED = "OCR_EXTRACTED"
    SYSTEM_DERIVED = "SYSTEM_DERIVED"
    USER_DECLARED = "USER_DECLARED"
    USER_CONFIRMED = "USER_CONFIRMED"
    VERIFIED = "VERIFIED"


class SourceType(StrEnum):
    BE_BUYER_DOMAIN = "BE_BUYER_DOMAIN"
    BE_SELLER_DOMAIN = "BE_SELLER_DOMAIN"
    CRAWLER = "CRAWLER"
