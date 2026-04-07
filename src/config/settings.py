from pydantic import Field
from pydantic_settings import BaseSettings


class KafkaSettings(BaseSettings):
    broker_urls: str = "localhost:9092"
    security_protocol: str = "PLAINTEXT"
    sasl_mechanism: str | None = None
    username: str | None = None
    password: str | None = None

    model_config = {"env_prefix": "KAFKA_", "env_file": ".env", "extra": "ignore"}


class Settings(BaseSettings):
    ai_services_url: str = "http://localhost:8001"
    product_collection: list[str] = Field(default=["hscode_jina_v3"])
    supplier_collection: list[str] = Field(default=["hscode_jina_v3"])
    buyer_collection: list[str] = Field(default=["hscode_jina_v3"])
    explore_market_collection: list[str] = Field(default=["hscode_jina_v3"])
    default_top_k: int = 10
    log_level: str = "INFO"
    kafka_search_topic: str = "search-events"
    kafka_consumer_group: str = "search-service"
    kafka_enabled: bool = True
    kafka: KafkaSettings = KafkaSettings()

    model_config = {"env_prefix": "SEARCH_", "env_file": ".env", "extra": "ignore"}


settings = Settings()
