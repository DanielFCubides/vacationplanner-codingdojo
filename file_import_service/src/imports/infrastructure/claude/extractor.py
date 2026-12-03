import base64
import logging
from typing import Any

import anthropic
from anthropic import AsyncAnthropic, transform_schema
from anthropic.types.beta import BetaMessage, BetaOutputConfigParam
from pydantic import ValidationError

from ...domain.entities.extracted_flight import ExtractedFlight
from ...domain.exceptions import ExtractionFailed
from ...domain.services.flight_extractor import IFlightExtractor
from ...domain.value_objects.booking_file import PDF, BookingFile
from .prompt import REQUEST, SYSTEM
from .schema import Extraction, to_domain

logger = logging.getLogger(__name__)

_UNREADABLE = "The file couldn't be read. Try again, or add the flight by hand."
_UNAVAILABLE = "The reading service is unavailable. Try again later."


class ClaudeFlightExtractor(IFlightExtractor):
    def __init__(self, client: AsyncAnthropic | None, model: str):
        self._client = client  # None when there is no model key
        self._model = model

    def is_configured(self) -> bool:
        return self._client is not None

    async def extract(self, file: BookingFile) -> tuple[ExtractedFlight, ...]:
        message = await self._ask(file)
        logger.info(
            "Model %s stopped with %s: %d input tokens, %d output tokens",
            message.model, message.stop_reason,
            message.usage.input_tokens, message.usage.output_tokens,
        )
        if message.stop_reason == "refusal":
            raise ExtractionFailed("The model declined to read this file.")
        if message.stop_reason == "max_tokens":
            raise ExtractionFailed("The file has too much in it to read at once.")

        # After a refusal fallback, only what follows the last switch is the answer.
        answer = ""
        for block in message.content:
            if block.type == "fallback":
                answer = ""
            elif block.type == "text":
                answer += block.text
        try:
            return to_domain(Extraction.model_validate_json(answer))
        except ValidationError:
            # Not chained: the validation error quotes what was read.
            raise ExtractionFailed(_UNREADABLE) from None

    async def _ask(self, file: BookingFile) -> BetaMessage:
        assert self._client is not None, "check is_configured() first"
        attachment: Any = {  # a document or an image block
            "type": "document" if file.media_type == PDF else "image",
            "source": {
                "type": "base64",
                "media_type": file.media_type,
                "data": base64.b64encode(file.content).decode(),
            },
        }
        output: BetaOutputConfigParam = {
            "effort": "medium",
            "format": {"type": "json_schema", "schema": transform_schema(Extraction)},
        }
        try:
            return await self._client.beta.messages.create(
                model=self._model,
                max_tokens=16000,
                system=SYSTEM,
                messages=[{
                    "role": "user",
                    "content": [attachment, {"type": "text", "text": REQUEST}],
                }],
                output_config=output,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.APITimeoutError:
            raise ExtractionFailed("Reading the file took too long. Try again.") from None
        except anthropic.APIStatusError as error:
            # The status only: an error message can quote the request.
            logger.warning("Model request failed with status %d", error.status_code)
            rejected = error.status_code in (400, 413)
            raise ExtractionFailed(_UNREADABLE if rejected else _UNAVAILABLE) from None
        except anthropic.APIError as error:
            logger.warning("Model request failed: %s", type(error).__name__)
            raise ExtractionFailed(_UNAVAILABLE) from None
