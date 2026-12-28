import logging
import os
import sys
from functools import cache

from opentelemetry import logs as otel_logs
from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource


@cache
def _configure_otel_logging() -> None:
    resource = Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "auth-service")})
    provider = LoggerProvider(resource=resource)
    exporter = OTLPLogExporter(
        endpoint=os.getenv("OTEL_EXPORTER_LOGS_ENDPOINT", "http://otel-collector:4318/v1/logs"),
    )
    provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
    otel_logs.set_logger_provider(provider)
    LoggingInstrumentor().instrument(set_logging_format=False)


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a stdout logger.

    OTLP log export is wired up (only when the collector is reachable) by
    ``telemetry.setup_telemetry`` via a handler on the root logger. This
    function only guarantees local stdout logging, which must always work
    regardless of whether the observability stack is running.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if not any(
        isinstance(handler, logging.StreamHandler) and
        handler.stream is sys.stdout
        for handler in logger.handlers
    ):
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    logger.propagate = True
    return logger
