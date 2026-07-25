from __future__ import annotations

import json

from app.ai.base import AIProviderBase
from app.ai.schemas import (
    AICandidateScoreRequest,
    AIMomentBrief,
    AIMomentBriefRequest,
    RawCandidateScorePayload,
    RawExtractionPayload,
)


class FallbackAIProvider(AIProviderBase):
    provider_name = "disabled"

    async def extract_preferences(self, text: str, timezone: str) -> str:
        payload = RawExtractionPayload(
            ambiguities=["AI-assisted extraction is currently unavailable."],
            missingDetails=["Describe your occasion, budget, colours, and size manually."],
        )
        return json.dumps(payload.model_dump(mode="json"))

    async def score_candidates(self, payload: AICandidateScoreRequest) -> str:
        return json.dumps(RawCandidateScorePayload(scores=[]).model_dump(mode="json"))

    async def compose_moment_brief(self, payload: AIMomentBriefRequest) -> str:
        colours = ", ".join(
            payload.preferredColours or payload.colourFamilies or ["balanced colours"]
        )
        styles = payload.styleKeywords or ["polished"]
        brief = AIMomentBrief(
            headline=f"{payload.occasion} style brief",
            aesthetic=(
                f"A {', '.join(styles[:2])} look for {payload.occasion.lower()} "
                f"with catalogue-backed pieces only."
            ),
            paletteNote=f"Prioritize {colours} where stocked items support it.",
            styleKeywords=styles,
            materialKeywords=[],
            searchTags=[payload.occasion.lower(), *[style.lower() for style in styles[:3]]],
            accessoryPriorities=payload.accessoryCategories,
            heroCategories=[],
            avoidNotes=[f"Avoid {colour.lower()}." for colour in payload.avoidedColours[:3]],
        )
        return json.dumps(brief.model_dump(mode="json"))
