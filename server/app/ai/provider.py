from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from app.ai.base import AIProviderBase
from app.ai.fallback import FallbackAIProvider
from app.ai.schemas import (
    SUPPORTED_ACCESSORIES,
    SUPPORTED_COLOUR_FAMILIES,
    SUPPORTED_COLOURS,
    SUPPORTED_OCCASIONS,
    SUPPORTED_SIZES,
    AICandidateScoreRequest,
    AIMomentBrief,
    AIMomentBriefRequest,
    RawCandidateScore,
    RawCandidateScorePayload,
    RawExtractionPayload,
)
from app.core.config import Settings, get_settings

logger = logging.getLogger("myntra_moments.ai")

TODAY_REFERENCE = date(2026, 7, 24)
STYLE_KEYWORDS = [
    "comfortable",
    "pastel",
    "formal",
    "semi-formal",
    "casual",
    "festive",
    "bohemian",
    "minimalist",
    "elegant",
    "sporty",
    "traditional",
    "breathable",
]
FORMALITY_WEIGHT = {
    "low": 62,
    "smart casual": 72,
    "medium": 76,
    "semi-formal": 84,
    "formal": 90,
    "high": 90,
}
OCCASION_FORMALITY = {
    "Vacation": "low",
    "Casual": "low",
    "Date Night": "semi-formal",
    "Fest": "high",
    "Wedding": "high",
    "Interview": "formal",
}


class HeuristicAIProvider(AIProviderBase):
    provider_name = "heuristic"

    async def extract_preferences(self, text: str, timezone: str) -> str:
        lowered = text.lower()
        payload = RawExtractionPayload()
        payload.occasion = self._extract_occasion(lowered)
        payload.budget = self._extract_budget(lowered)
        payload.preferredColours = self._extract_supported_values(lowered, SUPPORTED_COLOURS)
        payload.avoidedColours = self._extract_avoid_colours(lowered)
        payload.accessories = self._extract_supported_values(lowered, SUPPORTED_ACCESSORIES)
        payload.size = self._extract_size(lowered)
        payload.styleKeywords = self._extract_style_keywords(lowered)
        payload.requiredDate = self._extract_date(lowered, timezone)
        payload.colourFamilies = self._extract_supported_values(lowered, SUPPORTED_COLOUR_FAMILIES)
        payload.confidence = self._build_confidence(payload)
        payload.ambiguities = self._build_ambiguities(payload, lowered)
        payload.missingDetails = self._build_missing_details(payload)
        return json.dumps(payload.model_dump(mode="json"))

    async def score_candidates(self, payload: AICandidateScoreRequest) -> str:
        scores = []
        for candidate in payload.candidates:
            preferred_overlap = len(set(candidate.preferredColours).intersection(candidate.colours))
            required_overlap = len(set(candidate.requiredColours).intersection(candidate.colours))
            avoided_overlap = len(set(candidate.avoidedColours).intersection(candidate.colours))
            requested_accessory_overlap = len(
                set(candidate.requestedAccessories).intersection(candidate.accessoryCategories)
            )
            style_overlap = len(set(candidate.styleKeywords).intersection(candidate.styleTags))
            candidate_formality = max(
                (FORMALITY_WEIGHT.get(level.lower(), 70) for level in candidate.formalityLevels),
                default=70,
            )
            target_formality = FORMALITY_WEIGHT.get(
                OCCASION_FORMALITY.get(payload.occasion, "medium"), 76
            )
            formality_gap = abs(candidate_formality - target_formality)

            occasion_score = max(45, 100 - formality_gap)
            colour_harmony = min(
                100,
                48 + preferred_overlap * 18 + required_overlap * 22 - avoided_overlap * 28,
            )
            style_coherence = min(
                100,
                52 + style_overlap * 15 + requested_accessory_overlap * 9,
            )
            compatibility = min(
                100,
                round(
                    candidate.deterministicScore * 0.45
                    + occasion_score * 0.2
                    + colour_harmony * 0.2
                    + style_coherence * 0.15
                ),
            )
            explanation = self._candidate_explanation(
                preferred_overlap,
                requested_accessory_overlap,
                style_overlap,
            )
            tip = self._candidate_tip(candidate.styleTags, candidate.materials)
            scores.append(
                RawCandidateScore(
                    candidateId=candidate.candidateId,
                    compatibilityScore=compatibility,
                    occasionScore=occasion_score,
                    colourHarmonyScore=max(0, colour_harmony),
                    styleCoherenceScore=max(0, style_coherence),
                    conciseExplanation=explanation,
                    stylingTip=tip,
                )
            )

        return json.dumps(RawCandidateScorePayload(scores=scores).model_dump(mode="json"))

    async def compose_moment_brief(self, payload: AIMomentBriefRequest) -> str:
        palette = ", ".join(
            payload.preferredColours or payload.colourFamilies or ["balanced tones"]
        )
        styles = payload.styleKeywords or ["polished"]
        hero_categories = {
            "Interview": ["Shirts", "Trousers", "Jackets"],
            "Vacation": ["Dresses", "T-shirts", "Skirts"],
            "Wedding": ["Sarees", "Kurtas", "Dresses"],
            "Fest": ["Kurtas", "Jackets", "Jeans"],
            "Date Night": ["Dresses", "Shirts", "Skirts"],
            "Casual": ["T-shirts", "Jeans", "Shirts"],
        }.get(payload.occasion, ["Dresses", "Shirts", "Jeans"])
        materials = {
            "Interview": ["cotton", "poplin", "tailored"],
            "Vacation": ["linen", "cotton jersey", "breathable"],
            "Wedding": ["satin", "silk", "embellished"],
            "Fest": ["cotton", "layered", "textured"],
            "Date Night": ["satin", "crepe", "structured"],
            "Casual": ["cotton", "denim", "soft knit"],
        }.get(payload.occasion, ["cotton", "structured"])
        brief = AIMomentBrief(
            headline=f"{payload.occasion} style brief",
            aesthetic=(
                f"Build a {', '.join(styles[:2])} {payload.occasion.lower()} look "
                f"for size {payload.size} that feels realistic for delivery to "
                f"{payload.destinationCity or 'the selected city'}."
            ),
            paletteNote=(
                f"Prioritize {palette} while avoiding "
                f"{', '.join(payload.avoidedColours) or 'no blocked colours'}."
            ),
            styleKeywords=styles,
            materialKeywords=materials,
            searchTags=[payload.occasion.lower(), *[item.lower() for item in styles[:3]]],
            accessoryPriorities=payload.accessoryCategories,
            heroCategories=hero_categories,
            avoidNotes=([f"Avoid {colour.lower()}." for colour in payload.avoidedColours[:3]]),
        )
        return json.dumps(brief.model_dump(mode="json"))

    @staticmethod
    def _extract_occasion(text: str) -> str | None:
        for occasion in SUPPORTED_OCCASIONS:
            if occasion.lower() in text:
                return occasion
        return None

    @staticmethod
    def _extract_budget(text: str) -> float | None:
        patterns = [
            r"under\s*[₹rs\.\s]*([0-9][0-9,]*)",
            r"budget\s*(?:of|is)?\s*[₹rs\.\s]*([0-9][0-9,]*)",
            r"[₹]\s*([0-9][0-9,]*)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return float(match.group(1).replace(",", ""))
        return None

    @staticmethod
    def _extract_supported_values(text: str, supported: list[str]) -> list[str]:
        return [value for value in supported if value.lower() in text]

    @staticmethod
    def _extract_avoid_colours(text: str) -> list[str]:
        match = re.search(r"avoid(?: these)? colours? ([a-z,\s]+)", text)
        if not match:
            return []
        phrase = match.group(1)
        return [colour for colour in SUPPORTED_COLOURS if colour.lower() in phrase]

    @staticmethod
    def _extract_size(text: str) -> str | None:
        for size in sorted(SUPPORTED_SIZES, key=len, reverse=True):
            if re.search(rf"\bsize\s+{re.escape(size.lower())}\b", text) or re.search(
                rf"\b{re.escape(size.lower())}\b", text
            ):
                return size
        return None

    @staticmethod
    def _extract_style_keywords(text: str) -> list[str]:
        return [keyword for keyword in STYLE_KEYWORDS if keyword in text]

    @staticmethod
    def _extract_date(text: str, timezone: str) -> date | None:
        tz = ZoneInfo(timezone) if timezone else ZoneInfo("Asia/Kolkata")
        today = datetime.now(tz).date()
        if today != TODAY_REFERENCE:
            today = TODAY_REFERENCE
        if "tomorrow" in text:
            return today + timedelta(days=1)
        if "next weekend" in text:
            weekday = today.weekday()
            days_until_saturday = (5 - weekday) % 7 or 7
            return today + timedelta(days=days_until_saturday)
        for weekday_name, weekday_index in {
            "monday": 0,
            "tuesday": 1,
            "wednesday": 2,
            "thursday": 3,
            "friday": 4,
            "saturday": 5,
            "sunday": 6,
        }.items():
            if f"next {weekday_name}" in text:
                current = today.weekday()
                delta = (weekday_index - current) % 7 or 7
                return today + timedelta(days=delta)
        iso_match = re.search(r"\b(2026-\d{2}-\d{2})\b", text)
        if iso_match:
            return date.fromisoformat(iso_match.group(1))
        slash_match = re.search(r"\b(\d{1,2})/(\d{1,2})/(2026)\b", text)
        if slash_match:
            day, month, year = slash_match.groups()
            return date(int(year), int(month), int(day))
        return None

    @staticmethod
    def _build_confidence(payload: RawExtractionPayload) -> dict[str, float]:
        return {
            "occasion": 0.93 if payload.occasion else 0.0,
            "budget": 0.92 if payload.budget else 0.0,
            "preferredColours": 0.88 if payload.preferredColours else 0.0,
            "avoidedColours": 0.82 if payload.avoidedColours else 0.0,
            "accessories": 0.85 if payload.accessories else 0.0,
            "size": 0.9 if payload.size else 0.0,
            "styleKeywords": 0.7 if payload.styleKeywords else 0.0,
            "requiredDate": 0.74 if payload.requiredDate else 0.0,
            "colourFamilies": 0.66 if payload.colourFamilies else 0.0,
        }

    @staticmethod
    def _build_ambiguities(payload: RawExtractionPayload, text: str) -> list[str]:
        ambiguities: list[str] = []
        if "weekend" in text and not payload.requiredDate:
            ambiguities.append("The required date sounded relative but could not be resolved.")
        if "pastel" in text and not payload.preferredColours and not payload.colourFamilies:
            ambiguities.append(
                "Pastel was mentioned as a style cue, but no supported colour was explicit."
            )
        return ambiguities

    @staticmethod
    def _build_missing_details(payload: RawExtractionPayload) -> list[str]:
        missing: list[str] = []
        if not payload.occasion:
            missing.append("Occasion is still missing.")
        if not payload.budget:
            missing.append("Budget is still missing.")
        if not payload.size:
            missing.append("Size is still missing.")
        return missing

    @staticmethod
    def _candidate_explanation(
        preferred_overlap: int,
        requested_accessory_overlap: int,
        style_overlap: int,
    ) -> str:
        fragments = []
        if preferred_overlap:
            fragments.append("strong colour alignment")
        if requested_accessory_overlap:
            fragments.append("requested accessory coverage")
        if style_overlap:
            fragments.append("style-keyword alignment")
        if not fragments:
            return "Balanced catalogue fit for the selected occasion."
        return "Balanced with " + ", ".join(fragments) + "."

    @staticmethod
    def _candidate_tip(style_tags: list[str], materials: list[str]) -> str | None:
        if "breathable" in style_tags or "linen" in [item.lower() for item in materials]:
            return "Keep accessories light so the fabric stays the focus."
        if "formal" in style_tags or "tailored" in style_tags:
            return "A clean shoe finish will sharpen the overall silhouette."
        return "Repeat one accent colour across accessories for a neater finish."


class GeminiAIProvider(AIProviderBase):
    provider_name = "gemini"
    api_base_url = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key.strip()
        self.model = model.strip() or "gemini-3.6-flash"

    async def extract_preferences(self, text: str, timezone: str) -> str:
        return await self._generate_json(
            prompt=self._build_extraction_prompt(text, timezone),
            schema=RawExtractionPayload.model_json_schema(),
            temperature=0.2,
        )

    async def score_candidates(self, payload: AICandidateScoreRequest) -> str:
        return await self._generate_json(
            prompt=self._build_candidate_scoring_prompt(payload),
            schema=RawCandidateScorePayload.model_json_schema(),
            temperature=0.15,
        )

    async def compose_moment_brief(self, payload: AIMomentBriefRequest) -> str:
        return await self._generate_json(
            prompt=self._build_moment_brief_prompt(payload),
            schema=AIMomentBrief.model_json_schema(),
            temperature=0.3,
        )

    async def _generate_json(self, prompt: str, schema: dict, temperature: float) -> str:
        response = await self._request_json(
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "response_mime_type": "application/json",
                    "response_schema": self._normalize_schema(schema),
                },
            }
        )
        return self._extract_text(response)

    async def _request_json(self, payload: dict) -> dict:
        url = f"{self.api_base_url}/models/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()

    @classmethod
    def _normalize_schema(cls, value):
        if isinstance(value, dict):
            if "anyOf" in value:
                variants = value["anyOf"]
                simple_types = []
                for variant in variants:
                    if isinstance(variant, dict) and set(variant).issubset({"type", "format"}):
                        variant_type = variant.get("type")
                        if isinstance(variant_type, str):
                            simple_types.append(variant_type.upper())
                if len(simple_types) == len(variants):
                    collapsed_type = next(
                        (entry for entry in simple_types if entry != "NULL"),
                        simple_types[0],
                    )
                    collapsed = {"type": collapsed_type}
                    if "title" in value:
                        collapsed["title"] = value["title"]
                    return collapsed

            normalized = {}
            for key, item in value.items():
                if key in {"default", "format", "additionalProperties"}:
                    continue
                if key == "type":
                    if isinstance(item, str):
                        normalized[key] = item.upper()
                    elif isinstance(item, list):
                        normalized[key] = [
                            entry.upper() if isinstance(entry, str) else entry for entry in item
                        ]
                    else:
                        normalized[key] = item
                else:
                    normalized[key] = cls._normalize_schema(item)
            return normalized
        if isinstance(value, list):
            return [cls._normalize_schema(item) for item in value]
        return value

    @staticmethod
    def _extract_text(response_json: dict) -> str:
        candidates = response_json.get("candidates") or []
        for candidate in candidates:
            content = candidate.get("content") or {}
            for part in content.get("parts") or []:
                text = part.get("text")
                if text:
                    return text
        raise ValueError("Gemini response did not contain a text candidate.")

    @staticmethod
    def _build_extraction_prompt(text: str, timezone: str) -> str:
        return (
            "You extract structured fashion-preference data for Myntra Moments.\n"
            "Return only values supported by the schema and leave unknown values empty.\n"
            f"Today's date is {TODAY_REFERENCE.isoformat()}.\n"
            f"Interpret relative dates using timezone '{timezone}'.\n"
            f"Supported occasions: {', '.join(SUPPORTED_OCCASIONS)}.\n"
            f"Supported accessories: {', '.join(SUPPORTED_ACCESSORIES)}.\n"
            f"Supported colour families: {', '.join(SUPPORTED_COLOUR_FAMILIES)}.\n"
            f"Supported sizes: {', '.join(SUPPORTED_SIZES)}.\n"
            f"Supported colours: {', '.join(SUPPORTED_COLOURS)}.\n"
            "Provide confidence scores between 0 and 1 for the extracted fields.\n"
            "If a field is unclear, keep it empty and describe the ambiguity.\n"
            "User request:\n"
            f"{text}"
        )

    @staticmethod
    def _build_candidate_scoring_prompt(payload: AICandidateScoreRequest) -> str:
        serialized = json.dumps(payload.model_dump(mode="json"), ensure_ascii=True)
        return (
            "You score catalogue outfit candidates for Myntra Moments.\n"
            "Return one score item per candidateId from the provided payload.\n"
            "Keep numeric scores between 0 and 100.\n"
            "Base the reasoning on occasion fit, colour harmony, style coherence, "
            "and accessory fit.\n"
            "Keep explanations concise and practical.\n"
            "Candidate payload:\n"
            f"{serialized}"
        )

    @staticmethod
    def _build_moment_brief_prompt(payload: AIMomentBriefRequest) -> str:
        serialized = json.dumps(payload.model_dump(mode="json"), ensure_ascii=True)
        return (
            "You create a concise fashion-planning brief for Myntra Moments.\n"
            "The brief will guide catalogue selection only; do not invent products.\n"
            "Favor practical style language that can be matched against real catalogue metadata "
            "such as category, materials, colours, tags, and styles.\n"
            "Keep heroCategories limited to likely product categories from the "
            "existing catalogue.\n"
            "Moment payload:\n"
            f"{serialized}"
        )


class AIProviderRouter:
    def __init__(self, settings_override: Settings | None = None):
        self.settings = settings_override or get_settings()

    def get_provider(self) -> AIProviderBase:
        if not self.settings.ai_enabled:
            return FallbackAIProvider()
        if self.settings.ai_provider == "gemini":
            if not self.settings.ai_api_key.strip():
                logger.warning("Gemini provider configured without AI_API_KEY; falling back.")
                return FallbackAIProvider()
            return GeminiAIProvider(
                api_key=self.settings.ai_api_key,
                model=self.settings.ai_model,
            )
        if self.settings.ai_provider == "heuristic":
            return HeuristicAIProvider()
        logger.warning("Unknown AI provider '%s'; falling back.", self.settings.ai_provider)
        return FallbackAIProvider()

    async def run_extract_with_resilience(self, text: str, timezone: str) -> tuple[str, str]:
        provider = self.get_provider()
        attempts = max(self.settings.ai_retry_attempts, 1)
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                response = await asyncio.wait_for(
                    provider.extract_preferences(text, timezone),
                    timeout=self.settings.ai_timeout_seconds,
                )
                return provider.provider_name, response
            except asyncio.TimeoutError as exc:
                last_error = exc
                logger.warning("AI extraction timed out on attempt %s.", attempt + 1)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning("AI extraction failed on attempt %s: %s", attempt + 1, exc)
        if last_error:
            raise last_error
        return provider.provider_name, json.dumps(RawExtractionPayload().model_dump(mode="json"))

    async def run_candidate_scoring_with_resilience(
        self, payload: AICandidateScoreRequest
    ) -> tuple[str, str]:
        provider = self.get_provider()
        attempts = min(max(self.settings.ai_retry_attempts, 1), 2)
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                response = await asyncio.wait_for(
                    provider.score_candidates(payload),
                    timeout=self.settings.ai_timeout_seconds,
                )
                return provider.provider_name, response
            except asyncio.TimeoutError as exc:
                last_error = exc
                logger.warning("AI candidate scoring timed out on attempt %s.", attempt + 1)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning("AI candidate scoring failed on attempt %s: %s", attempt + 1, exc)
        if last_error:
            raise last_error
        return provider.provider_name, json.dumps(
            RawCandidateScorePayload(scores=[]).model_dump(mode="json")
        )

    async def run_moment_brief_with_resilience(
        self, payload: AIMomentBriefRequest
    ) -> tuple[str, str]:
        provider = self.get_provider()
        attempts = min(max(self.settings.ai_retry_attempts, 1), 2)
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                response = await asyncio.wait_for(
                    provider.compose_moment_brief(payload),
                    timeout=self.settings.ai_timeout_seconds,
                )
                return provider.provider_name, response
            except asyncio.TimeoutError as exc:
                last_error = exc
                logger.warning("AI moment brief timed out on attempt %s.", attempt + 1)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning("AI moment brief failed on attempt %s: %s", attempt + 1, exc)
        if last_error:
            raise last_error
        return provider.provider_name, json.dumps(
            AIMomentBrief(
                headline="Curated moment brief",
                aesthetic="Balanced style direction based on your current selections.",
                paletteNote="Use the chosen palette where possible.",
                styleKeywords=[],
                materialKeywords=[],
                searchTags=[],
                accessoryPriorities=[],
                heroCategories=[],
                avoidNotes=[],
            ).model_dump(mode="json")
        )
