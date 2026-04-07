import asyncio
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from src.api.blog import router as blog_router
from src.api.search import router as search_router
from src.config.settings import settings
from src.deps.kafka import close_kafka, get_consumer

structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(20),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


async def kafka_consumer_task() -> None:
    if not settings.kafka_enabled:
        return
    try:
        consumer = await get_consumer()
        logger.info("kafka_consumer_started", topic=settings.kafka_search_topic)
        async for msg in consumer:
            logger.info(
                "kafka_message_received",
                topic=msg.topic,
                partition=msg.partition,
                offset=msg.offset,
                value=msg.value.decode("utf-8") if msg.value else None,
            )
    except asyncio.CancelledError:
        logger.info("kafka_consumer_stopped")
    except Exception as e:
        logger.error("kafka_consumer_error", error=str(e))


@asynccontextmanager
async def lifespan(app: FastAPI):
    consumer_task = None
    if settings.kafka_enabled:
        consumer_task = asyncio.create_task(kafka_consumer_task())
    yield
    if consumer_task:
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            pass
    await close_kafka()


def create_app() -> FastAPI:
    app = FastAPI(
        title="BFM Search Service",
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "bfm-search"}

    app.include_router(blog_router)
    app.include_router(search_router)
    return app
