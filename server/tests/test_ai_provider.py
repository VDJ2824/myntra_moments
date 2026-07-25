import json

import pytest

from app.ai.fallback import FallbackAIProvider
from app.ai.provider import AIProviderRouter, GeminiAIProvider
from app.ai.schemas import AICandidateInput, AICandidateScoreRequest
from app.core.config import Settings


class StubGeminiProvider(GeminiAIProvider):
    def __init__(self, response_payload: dict):
        super().__init__(api_key="test-key", model="gemini-3.6-flash")
        self.response_payload = response_payload
        self.last_payload = None

    async def _request_json(self, payload: dict) -> dict:
        self.last_payload = payload
        return self.response_payload


@pytest.mark.asyncio
async def test_gemini_extract_preferences_uses_structured_output_payload():
    provider = StubGeminiProvider(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "occasion": "Vacation",
                                        "budget": 5000,
                                        "preferredColours": ["Coral"],
                                        "avoidedColours": [],
                                        "accessories": ["Sunglasses"],
                                        "size": "M",
                                        "styleKeywords": ["comfortable"],
                                        "requiredDate": "2026-07-25",
                                        "colourFamilies": ["Warm"],
                                        "confidence": {"occasion": 0.92},
                                        "ambiguities": [],
                                        "missingDetails": [],
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
    )

    result = await provider.extract_preferences("Need a coral vacation look", "Asia/Kolkata")

    assert json.loads(result)["occasion"] == "Vacation"
    assert provider.last_payload["generationConfig"]["response_mime_type"] == "application/json"
    prompt = provider.last_payload["contents"][0]["parts"][0]["text"]
    assert "Supported occasions" in prompt
    assert "Need a coral vacation look" in prompt


@pytest.mark.asyncio
async def test_gemini_score_candidates_returns_candidate_json():
    provider = StubGeminiProvider(
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {
                                "text": json.dumps(
                                    {
                                        "scores": [
                                            {
                                                "candidateId": "look-1",
                                                "compatibilityScore": 88,
                                                "occasionScore": 84,
                                                "colourHarmonyScore": 90,
                                                "styleCoherenceScore": 83,
                                                "conciseExplanation": (
                                                    "Strong colour and occasion alignment."
                                                ),
                                                "stylingTip": "Use a light sandal to keep it easy.",
                                            }
                                        ]
                                    }
                                )
                            }
                        ]
                    }
                }
            ]
        }
    )
    payload = AICandidateScoreRequest(
        occasion="Vacation",
        candidates=[
            AICandidateInput(
                candidateId="look-1",
                deterministicScore=82,
                occasion="Vacation",
                colours=["Coral"],
                styleTags=["comfortable"],
                patterns=[],
                materials=["Cotton"],
                formalityLevels=["low"],
                accessoryCategories=["Sunglasses"],
                preferredColours=["Coral"],
                requiredColours=[],
                avoidedColours=[],
                requestedAccessories=["Sunglasses"],
                styleKeywords=["comfortable"],
                budgetRemainingPaise=120000,
            )
        ],
    )

    result = await provider.score_candidates(payload)

    parsed = json.loads(result)
    assert parsed["scores"][0]["candidateId"] == "look-1"
    prompt = provider.last_payload["contents"][0]["parts"][0]["text"]
    assert "Candidate payload" in prompt
    assert "look-1" in prompt


def test_router_returns_gemini_provider_when_configured():
    router = AIProviderRouter(
        Settings(
            ai_enabled=True,
            ai_provider="gemini",
            ai_api_key="real-key",
            ai_model="gemini-3.6-flash",
            jwt_secret="this-is-a-long-enough-test-secret",
        )
    )

    provider = router.get_provider()

    assert isinstance(provider, GeminiAIProvider)
    assert provider.provider_name == "gemini"


def test_router_falls_back_when_gemini_key_is_missing():
    router = AIProviderRouter(
        Settings(
            ai_enabled=True,
            ai_provider="gemini",
            ai_api_key="",
            ai_model="gemini-3.6-flash",
            jwt_secret="this-is-a-long-enough-test-secret",
        )
    )

    provider = router.get_provider()

    assert isinstance(provider, FallbackAIProvider)
