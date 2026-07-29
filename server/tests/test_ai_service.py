import json

import pytest
from fastapi import HTTPException

from app.services.ai_service import AIService


class StubProvider:
    def __init__(self, provider_name: str):
        self.provider_name = provider_name


class StubRouter:
    def __init__(self, provider_name: str, payload=None, error=None):
        self.provider_name = provider_name
        self.payload = payload
        self.error = error

    def get_provider(self):
        return StubProvider(self.provider_name)

    async def run_with_resilience(self, text: str, timezone: str):
        if self.error:
            raise self.error
        return self.provider_name, self.payload


@pytest.mark.asyncio
async def test_successful_ai_extraction_returns_supported_values():
    router = StubRouter(
        "heuristic",
        json.dumps(
            {
                "occasion": "Vacation",
                "budget": 5000,
                "preferredColours": ["Coral", "Pastel Pink"],
                "avoidedColours": ["Black"],
                "accessories": ["Sunglasses", "Footwear"],
                "size": "M",
                "styleKeywords": ["comfortable", "pastel"],
                "requiredDate": "2026-07-30",
                "colourFamilies": ["Pastels"],
                "confidence": {
                    "occasion": 0.94,
                    "budget": 0.91,
                    "preferredColours": 0.86,
                    "avoidedColours": 0.7,
                    "accessories": 0.83,
                    "size": 0.9,
                    "styleKeywords": 0.64,
                    "requiredDate": 0.72,
                    "colourFamilies": 0.68,
                },
                "ambiguities": [],
                "missingDetails": [],
            }
        ),
    )

    result = await AIService(router).extract_preferences(
        "Comfortable pastel vacation look under ₹5000 with sunglasses.", "Asia/Kolkata"
    )

    extraction = result["extraction"]
    assert extraction["available"] is True
    assert extraction["occasion"]["value"] == "Vacation"
    assert extraction["budget"]["value"] == 5000
    assert extraction["preferredColours"]["value"] == ["Coral", "Pastel Pink"]
    assert extraction["requiredDate"]["value"] == "2026-07-30"


@pytest.mark.asyncio
async def test_invalid_ai_json_raises_http_exception():
    router = StubRouter("heuristic", "{not-json")

    with pytest.raises(HTTPException) as exc:
        await AIService(router).extract_preferences("bad", "Asia/Kolkata")

    assert exc.value.status_code == 502
    assert exc.value.detail == "AI provider returned invalid JSON."


@pytest.mark.asyncio
async def test_unsupported_ai_values_are_ignored_safely():
    router = StubRouter(
        "heuristic",
        json.dumps(
            {
                "occasion": "Party",
                "budget": 7000,
                "preferredColours": ["Coral", "Ultraviolet"],
                "avoidedColours": ["Invisible"],
                "accessories": ["Jetpack", "Footwear"],
                "size": "Mega",
                "styleKeywords": [],
                "requiredDate": "2026-07-30",
                "colourFamilies": ["Pastels", "Galactic"],
                "confidence": {
                    "occasion": 0.93,
                    "budget": 0.8,
                    "preferredColours": 0.9,
                    "avoidedColours": 0.7,
                    "accessories": 0.8,
                    "size": 0.87,
                    "requiredDate": 0.75,
                    "colourFamilies": 0.7,
                },
                "ambiguities": [],
                "missingDetails": [],
            }
        ),
    )

    result = await AIService(router).extract_preferences("unsupported values", "Asia/Kolkata")

    extraction = result["extraction"]
    assert extraction["occasion"]["value"] is None
    assert extraction["size"]["value"] is None
    assert extraction["preferredColours"]["value"] == ["Coral"]
    assert extraction["accessories"]["value"] == ["Footwear"]
    assert extraction["colourFamilies"]["value"] == ["Pastels"]
    assert any("Unsupported accessories" in item for item in extraction["ambiguities"])


@pytest.mark.asyncio
async def test_low_confidence_extraction_is_left_unapplied():
    router = StubRouter(
        "heuristic",
        json.dumps(
            {
                "occasion": "Wedding",
                "budget": 12000,
                "preferredColours": ["Coral"],
                "avoidedColours": [],
                "accessories": [],
                "size": "L",
                "styleKeywords": [],
                "requiredDate": "2026-07-31",
                "colourFamilies": [],
                "confidence": {
                    "occasion": 0.42,
                    "budget": 0.51,
                    "preferredColours": 0.48,
                    "size": 0.45,
                    "requiredDate": 0.43,
                },
                "ambiguities": [],
                "missingDetails": [],
            }
        ),
    )

    result = await AIService(router).extract_preferences("low confidence values", "Asia/Kolkata")

    extraction = result["extraction"]
    assert extraction["occasion"]["value"] is None
    assert extraction["occasion"]["suggestion"] == "Wedding"
    assert extraction["budget"]["value"] is None
    assert extraction["requiredDate"]["value"] is None
    assert extraction["requiredDate"]["suggestion"] == "2026-07-31"


@pytest.mark.asyncio
async def test_ai_timeout_returns_graceful_fallback():
    router = StubRouter("heuristic", error=TimeoutError())

    result = await AIService(router).extract_preferences("timeout please", "Asia/Kolkata")

    extraction = result["extraction"]
    assert extraction["available"] is False
    assert any("timed out" in item for item in extraction["ambiguities"])


@pytest.mark.asyncio
async def test_ai_disabled_returns_graceful_fallback():
    router = StubRouter("disabled", payload=json.dumps({}))

    result = await AIService(router).extract_preferences("manual only", "Asia/Kolkata")

    extraction = result["extraction"]
    assert extraction["available"] is False
    assert extraction["provider"] == "disabled"
