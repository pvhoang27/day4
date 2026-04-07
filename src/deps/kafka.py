import ssl

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from src.config.settings import settings

_producer: AIOKafkaProducer | None = None
_consumer: AIOKafkaConsumer | None = None


async def get_producer() -> AIOKafkaProducer:
    global _producer
    if _producer is None:
        config: dict[str, str | None] = {"bootstrap_servers": settings.kafka.broker_urls}
        if settings.kafka.security_protocol != "PLAINTEXT":
            config["security_protocol"] = settings.kafka.security_protocol
            config["sasl_mechanism"] = settings.kafka.sasl_mechanism
            config["sasl_plain_username"] = settings.kafka.username
            config["sasl_plain_password"] = settings.kafka.password
        if settings.kafka.security_protocol in ("SSL", "SASL_SSL"):
            config["ssl_context"] = ssl.create_default_context()
        _producer = AIOKafkaProducer(**config)
        await _producer.start()
    return _producer


async def get_consumer() -> AIOKafkaConsumer:
    global _consumer
    if _consumer is None:
        config: dict[str, str | None] = {
            "bootstrap_servers": settings.kafka.broker_urls,
            "group_id": settings.kafka_consumer_group,
            "auto_offset_reset": "latest",
            "request_timeout_ms": 30000,
            "connections_max_idle_ms": 540000,
        }
        if settings.kafka.security_protocol != "PLAINTEXT":
            config["security_protocol"] = settings.kafka.security_protocol
            config["sasl_mechanism"] = settings.kafka.sasl_mechanism
            config["sasl_plain_username"] = settings.kafka.username
            config["sasl_plain_password"] = settings.kafka.password
        if settings.kafka.security_protocol in ("SSL", "SASL_SSL"):
            config["ssl_context"] = ssl.create_default_context()
        _consumer = AIOKafkaConsumer(settings.kafka_search_topic, **config)
        await _consumer.start()
    return _consumer


async def close_kafka() -> None:
    global _producer, _consumer
    if _producer is not None:
        await _producer.stop()
        _producer = None
    if _consumer is not None:
        await _consumer.stop()
        _consumer = None
