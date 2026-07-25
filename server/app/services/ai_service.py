from __future__ import annotations

import json
import logging
from collections import Counter

from fastapi import HTTPException, status

from app.ai.provider import AIProviderRouter
from app.ai.schemas import (
    SUPPORTED_ACCESSORIES,
    SUPPORTED_COLOUR_FAMILIES,
    SUPPORTED_COLOURS,
    SUPPORTED_OCCASIONS,
    SUPPORTED_SIZES,
    AICandidateScoreEnvelope,
    AICandidateScoreRequest,
    AIExtractResult,
    AIMomentBrief,
    AIMomentBriefRequest,
    CandidateScoreResult,
    ExtractedField,
    RawCandidateScorePayload,
    RawExtractionPayload,
)
from app.schemas.assistant import RecommendationModificationAction

logger = logging.getLogger("myntra_moments.ai")
LOW_CONFIDENCE_THRESHOLD = 0.65
FORMALITY_STYLE_MAP = {
    "increase_formality": ["formal", "tailored", "elegant"],
    "decrease_formality": ["casual", "comfortable", "relaxed"],
}


class AIService:
    def __init__(self, provider_router: AIProviderRouter):
        self.provider_router = provider_router

    async def extract_preferences(self, text: str, timezone: str) -> dict:
        provider_name = self.provider_router.get_provider().provider_name
        if provider_name == "disabled":
            return self._disabled_result(provider_name)

        try:
            provider_name, raw_json = await self._run_extract(text, timezone)
        except TimeoutError:
            return self._disabled_result(
                provider_name,
                ambiguity="AI extraction timed out. You can continue manually.",
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("AI extraction unavailable: %s", exc)
            return self._disabled_result(
                provider_name,
                ambiguity="AI extraction is temporarily unavailable. You can continue manually.",
            )

        try:
            parsed = RawExtractionPayload(**json.loads(raw_json))
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI provider returned invalid JSON.",
            ) from exc

        return self._sanitize(provider_name, parsed)

    async def score_candidates(
        self,
        payload: AICandidateScoreRequest,
    ) -> AICandidateScoreEnvelope:
        provider_name = self.provider_router.get_provider().provider_name
        if provider_name == "disabled":
            return self._fallback_candidate_scores(provider_name)

        try:
            provider_name, raw_json = await self._run_candidate_scoring(payload)
        except TimeoutError:
            return self._fallback_candidate_scores(provider_name)
        except Exception as exc:  # noqa: BLE001
            logger.warning("AI candidate scoring unavailable: %s", exc)
            return self._fallback_candidate_scores(provider_name)

        try:
            parsed = RawCandidateScorePayload(**json.loads(raw_json))
        except json.JSONDecodeError:
            return self._fallback_candidate_scores(provider_name)

        valid_ids = {candidate.candidateId for candidate in payload.candidates}
        scores: list[CandidateScoreResult] = []
        for item in parsed.scores:
            if item.candidateId not in valid_ids:
                logger.warning("Ignoring unknown AI candidate id: %s", item.candidateId)
                return self._fallback_candidate_scores(provider_name)
            scores.append(CandidateScoreResult(**item.model_dump(mode="python")))

        return AICandidateScoreEnvelope(
            provider=provider_name,
            usedFallback=False,
            scores=scores,
        )

    async def suggest_moment_names(
        self,
        occasion: str,
        preferred_colours: list[str],
        style_keywords: list[str],
    ) -> list[str]:
        colour = preferred_colours[0] if preferred_colours else "Styled"
        style = style_keywords[0].title() if style_keywords else "Curated"
        base = [
            f"{colour} {occasion} Edit",
            f"{style} {occasion} Plan",
            f"{occasion} Ready Look",
        ]
        return [name[:120] for name in base]

    async def modify_recommendation(self, payload) -> dict:
        provider_name = self.provider_router.get_provider().provider_name
        used_fallback = provider_name == "disabled"
        actions = self._parse_modification_actions(payload.userMessage, payload.currentSelection)
        if not actions:
            actions = [RecommendationModificationAction(action="change_style", styleKeywords=[])]
            used_fallback = True
        return {
            "provider": provider_name,
            "usedFallback": used_fallback,
            "actions": [action.model_dump(mode="json") for action in actions],
            "changeSummary": self._summarize_actions(actions),
        }

    async def summarize_reviews(self, reviews: list[dict]) -> dict:
        provider_name = self.provider_router.get_provider().provider_name
        used_fallback = provider_name == "disabled"
        comments = [review.get("comment", "") for review in reviews]
        positives = self._top_terms(
            comments,
            {"great", "comfortable", "beautiful", "love", "soft"},
        )
        complaints = self._top_terms(
            comments,
            {"tight", "late", "itchy", "thin", "faded"},
        )
        fit = Counter(
            review.get("fitFeedback", "") for review in reviews if review.get("fitFeedback")
        )
        quality = Counter(
            review.get("qualityFeedback", "") for review in reviews if review.get("qualityFeedback")
        )
        colour_accuracy = Counter(
            review.get("colourAccuracy", "") for review in reviews if review.get("colourAccuracy")
        )
        average_rating = sum(review.get("rating", 0) for review in reviews) / max(len(reviews), 1)
        if average_rating >= 4:
            sentiment = "Mostly positive"
        elif average_rating >= 3:
            sentiment = "Mixed"
        else:
            sentiment = "Mostly critical"
        return {
            "provider": provider_name,
            "usedFallback": used_fallback,
            "overallSentiment": sentiment,
            "mostCommonPositives": positives or ["Comfort received the strongest signal."],
            "mostCommonComplaints": complaints or ["No repeated complaint stood out strongly."],
            "fitSummary": self._counter_summary(fit, "Fit feedback varied across reviewers."),
            "qualitySummary": self._counter_summary(
                quality, "Quality feedback varied across reviewers."
            ),
            "colourAccuracySummary": self._counter_summary(
                colour_accuracy,
                "Colour-accuracy feedback varied across reviewers.",
            ),
        }

    async def compose_moment_brief(self, payload: AIMomentBriefRequest) -> dict:
        provider_name = self.provider_router.get_provider().provider_name
        used_fallback = provider_name == "disabled"
        if provider_name == "disabled":
            brief = self._fallback_moment_brief(payload)
            return {
                "provider": provider_name,
                "usedFallback": True,
                "brief": brief.model_dump(mode="json"),
            }

        try:
            provider_name, raw_json = await self._run_moment_brief(payload)
        except TimeoutError:
            brief = self._fallback_moment_brief(payload)
            return {
                "provider": provider_name,
                "usedFallback": True,
                "brief": brief.model_dump(mode="json"),
            }
        except Exception as exc:  # noqa: BLE001
            logger.warning("AI moment brief unavailable: %s", exc)
            brief = self._fallback_moment_brief(payload)
            return {
                "provider": provider_name,
                "usedFallback": True,
                "brief": brief.model_dump(mode="json"),
            }

        try:
            brief = AIMomentBrief(**json.loads(raw_json))
        except json.JSONDecodeError:
            brief = self._fallback_moment_brief(payload)
            used_fallback = True
        return {
            "provider": provider_name,
            "usedFallback": used_fallback,
            "brief": brief.model_dump(mode="json"),
        }

    async def _run_extract(self, text: str, timezone: str) -> tuple[str, str]:
        if hasattr(self.provider_router, "run_extract_with_resilience"):
            return await self.provider_router.run_extract_with_resilience(text, timezone)
        return await self.provider_router.run_with_resilience(text, timezone)

    async def _run_candidate_scoring(
        self,
        payload: AICandidateScoreRequest,
    ) -> tuple[str, str]:
        if hasattr(self.provider_router, "run_candidate_scoring_with_resilience"):
            return await self.provider_router.run_candidate_scoring_with_resilience(payload)
        raise TimeoutError

    async def _run_moment_brief(
        self,
        payload: AIMomentBriefRequest,
    ) -> tuple[str, str]:
        if hasattr(self.provider_router, "run_moment_brief_with_resilience"):
            return await self.provider_router.run_moment_brief_with_resilience(payload)
        raise TimeoutError

    def _fallback_candidate_scores(self, provider_name: str) -> AICandidateScoreEnvelope:
        return AICandidateScoreEnvelope(
            provider=provider_name,
            usedFallback=True,
            scores=[],
        )

    def _disabled_result(self, provider_name: str, ambiguity: str | None = None) -> dict:
        ambiguities = [ambiguity] if ambiguity else ["AI extraction is currently disabled."]
        result = AIExtractResult(
            available=False,
            provider=provider_name,
            occasion=ExtractedField(),
            budget=ExtractedField(),
            preferredColours=ExtractedField(value=[], confidence=0),
            avoidedColours=ExtractedField(value=[], confidence=0),
            accessories=ExtractedField(value=[], confidence=0),
            size=ExtractedField(),
            styleKeywords=ExtractedField(value=[], confidence=0),
            requiredDate=ExtractedField(),
            colourFamilies=ExtractedField(value=[], confidence=0),
            ambiguities=ambiguities,
            missingDetails=["Please complete the wizard manually."],
        )
        return {"extraction": result.model_dump(mode="json")}

    def _fallback_moment_brief(self, payload: AIMomentBriefRequest) -> AIMomentBrief:
        palette = ", ".join(
            payload.preferredColours or payload.colourFamilies or ["balanced tones"]
        )
        accessories = payload.accessoryCategories or ["optional accessories"]
        styles = payload.styleKeywords or ["polished"]
        return AIMomentBrief(
            headline=f"{payload.occasion} moment brief",
            aesthetic=(
                f"A {styles[0]} look for {payload.occasion.lower()} plans that stays practical "
                f"for size {payload.size} and the selected delivery location."
            ),
            paletteNote=f"Lean into {palette} and keep the overall mix cohesive.",
            styleKeywords=styles[:4],
            materialKeywords=["cotton", "structured", "breathable"][: max(1, min(3, len(styles)))],
            searchTags=[payload.occasion.lower(), *[item.lower() for item in styles[:3]]],
            accessoryPriorities=accessories[:3],
            heroCategories=[],
            avoidNotes=[f"Avoid {colour.lower()}." for colour in payload.avoidedColours[:3]],
        )

    def _sanitize(self, provider_name: str, parsed: RawExtractionPayload) -> dict:
        ambiguities = list(parsed.ambiguities)

        occasion_value, occasion_confidence = self._sanitize_single(
            parsed.occasion,
            SUPPORTED_OCCASIONS,
            parsed.confidence.get("occasion", 0),
        )
        size_value, size_confidence = self._sanitize_single(
            parsed.size,
            SUPPORTED_SIZES,
            parsed.confidence.get("size", 0),
        )
        preferred_colours = self._sanitize_list(
            parsed.preferredColours,
            SUPPORTED_COLOURS,
            ambiguities,
            "preferred colours",
        )
        avoided_colours = self._sanitize_list(
            parsed.avoidedColours,
            SUPPORTED_COLOURS,
            ambiguities,
            "avoided colours",
        )
        accessories = self._sanitize_list(
            parsed.accessories,
            SUPPORTED_ACCESSORIES,
            ambiguities,
            "accessories",
        )
        colour_families = self._sanitize_list(
            parsed.colourFamilies,
            SUPPORTED_COLOUR_FAMILIES,
            ambiguities,
            "colour families",
        )
        budget = parsed.budget if parsed.budget and parsed.budget > 0 else None
        budget_confidence = parsed.confidence.get("budget", 0) if budget else 0
        required_date_confidence = parsed.confidence.get("requiredDate", 0)
        required_date = None
        if parsed.requiredDate and required_date_confidence >= LOW_CONFIDENCE_THRESHOLD:
            required_date = parsed.requiredDate
        elif parsed.requiredDate:
            ambiguities.append(
                "Required date was detected with low confidence and was left unapplied."
            )

        style_keywords = []
        if parsed.confidence.get("styleKeywords", 0) >= 0.55:
            style_keywords = parsed.styleKeywords

        result = AIExtractResult(
            available=True,
            provider=provider_name,
            occasion=ExtractedField(
                value=self._apply_if_confident(occasion_value, occasion_confidence),
                confidence=occasion_confidence,
                suggestion=self._suggest_if_low(occasion_value, occasion_confidence),
                ambiguous=self._is_low_confidence(occasion_value, occasion_confidence),
            ),
            budget=ExtractedField(
                value=self._apply_if_confident(budget, budget_confidence),
                confidence=budget_confidence,
                suggestion=self._suggest_budget(budget, budget_confidence),
                ambiguous=self._is_low_confidence(budget, budget_confidence),
            ),
            preferredColours=ExtractedField(
                value=self._apply_list_if_confident(
                    preferred_colours,
                    parsed.confidence.get("preferredColours", 0),
                ),
                confidence=parsed.confidence.get("preferredColours", 0),
                suggestion=self._suggest_list_if_low(
                    preferred_colours,
                    parsed.confidence.get("preferredColours", 0),
                ),
                ambiguous=self._is_low_confidence(
                    preferred_colours,
                    parsed.confidence.get("preferredColours", 0),
                ),
            ),
            avoidedColours=ExtractedField(
                value=avoided_colours,
                confidence=parsed.confidence.get("avoidedColours", 0),
            ),
            accessories=ExtractedField(
                value=accessories,
                confidence=parsed.confidence.get("accessories", 0),
            ),
            size=ExtractedField(
                value=self._apply_if_confident(size_value, size_confidence),
                confidence=size_confidence,
                suggestion=self._suggest_if_low(size_value, size_confidence),
                ambiguous=self._is_low_confidence(size_value, size_confidence),
            ),
            styleKeywords=ExtractedField(
                value=style_keywords,
                confidence=parsed.confidence.get("styleKeywords", 0),
            ),
            requiredDate=ExtractedField(
                value=required_date,
                confidence=required_date_confidence,
                suggestion=self._suggest_date(parsed.requiredDate, required_date),
                ambiguous=bool(parsed.requiredDate and required_date is None),
            ),
            colourFamilies=ExtractedField(
                value=colour_families,
                confidence=parsed.confidence.get("colourFamilies", 0),
            ),
            ambiguities=ambiguities,
            missingDetails=parsed.missingDetails,
        )
        return {"extraction": result.model_dump(mode="json")}

    def _parse_modification_actions(
        self,
        message: str,
        current_selection: list,
    ) -> list[RecommendationModificationAction]:
        lowered = message.lower()
        actions: list[RecommendationModificationAction] = []
        category_map = {
            "shoes": "Footwear",
            "shoe": "Footwear",
            "footwear": "Footwear",
            "watch": "Watch",
            "jewellery": "Jewellery",
            "jewelry": "Jewellery",
            "bag": "Handbag",
            "handbag": "Handbag",
            "belt": "Belt",
            "scarf": "Scarf",
            "sunglasses": "Sunglasses",
        }
        if "more formal" in lowered or "formal" in lowered:
            actions.append(RecommendationModificationAction(action="increase_formality"))
        if "cheaper" in lowered or "reduce budget" in lowered:
            actions.append(
                RecommendationModificationAction(action="reduce_budget", budgetDelta=1500)
            )
        if "earlier" in lowered or "arrives earlier" in lowered or "faster" in lowered:
            actions.append(RecommendationModificationAction(action="prioritize_delivery"))
        if "darker" in lowered:
            actions.append(
                RecommendationModificationAction(
                    action="avoid_colours",
                    colourPreferences=["White", "Ivory", "Pastel Pink", "Pastel Blue", "Peach"],
                )
            )
            actions.append(
                RecommendationModificationAction(
                    action="prefer_colours",
                    colourPreferences=["Black", "Navy", "Maroon", "Brown"],
                )
            )
        for colour in SUPPORTED_COLOURS:
            if colour.lower() in lowered and ("show" in lowered or "prefer" in lowered):
                actions.append(
                    RecommendationModificationAction(
                        action="prefer_colours",
                        colourPreferences=[colour],
                    )
                )
                break
        for colour in SUPPORTED_COLOURS:
            if colour.lower() in lowered and "avoid" in lowered:
                actions.append(
                    RecommendationModificationAction(
                        action="avoid_colours",
                        colourPreferences=[colour],
                    )
                )
                break
        for token, category in category_map.items():
            if f"remove {token}" in lowered or f"without {token}" in lowered:
                actions.append(
                    RecommendationModificationAction(
                        action="remove_accessory",
                        targetCategory=category,
                    )
                )
            if f"add {token}" in lowered:
                actions.append(
                    RecommendationModificationAction(
                        action="add_accessory",
                        targetCategory=category,
                    )
                )
            if f"replace the {token}" in lowered or f"replace {token}" in lowered:
                actions.append(
                    RecommendationModificationAction(
                        action="replace_category",
                        targetCategory=category,
                    )
                )
        if (
            "change accessories" in lowered
            or "keep the dress" in lowered
            or "keep the shirt" in lowered
        ):
            for item in current_selection:
                category_name = item.category.lower()
                subcategory_name = item.subcategory.lower()
                if category_name not in {
                    "footwear",
                    "watches",
                    "belts",
                } and subcategory_name not in {
                    "footwear",
                    "handbags",
                    "jewellery",
                    "watches",
                    "belts",
                    "sunglasses",
                    "scarf",
                }:
                    actions.append(
                        RecommendationModificationAction(
                            action="keep_product",
                            targetProductName=item.productName,
                        )
                    )
                    break
        if "why was this recommended" in lowered:
            actions.append(
                RecommendationModificationAction(action="change_style", styleKeywords=[])
            )
        return actions

    @staticmethod
    def _summarize_actions(actions: list[RecommendationModificationAction]) -> list[str]:
        summaries = []
        for action in actions:
            if action.action == "reduce_budget":
                summaries.append("Tightened the budget to look for lower-cost combinations.")
            elif action.action == "prioritize_delivery":
                summaries.append("Shifted the ranking toward earlier-delivery combinations.")
            elif action.action == "increase_formality":
                summaries.append("Added more formal styling cues.")
            elif action.action == "prefer_colours" and action.colourPreferences:
                summaries.append(
                    f"Prioritized colours such as {', '.join(action.colourPreferences)}."
                )
            elif action.action == "avoid_colours" and action.colourPreferences:
                summaries.append(f"Avoided colours such as {', '.join(action.colourPreferences)}.")
            elif action.targetCategory:
                summaries.append(f"Updated the {action.targetCategory} preference.")
            elif action.targetProductName:
                summaries.append(
                    f"Tried to preserve {action.targetProductName} as the anchor piece."
                )
        return summaries or [
            "Kept the original preference set because no safe structured change was detected."
        ]

    @staticmethod
    def _top_terms(comments: list[str], terms: set[str]) -> list[str]:
        counter = Counter()
        for comment in comments:
            lowered = comment.lower()
            for term in terms:
                if term in lowered:
                    counter[term] += 1
        return [term.title() for term, _ in counter.most_common(3)]

    @staticmethod
    def _counter_summary(counter: Counter, fallback: str) -> str:
        if not counter:
            return fallback
        label, count = counter.most_common(1)[0]
        return f"Most mentions described this area as {label.lower()} ({count} reviews)."

    @staticmethod
    def _sanitize_single(
        value: str | None,
        supported: list[str],
        confidence: float,
    ) -> tuple[str | None, float]:
        if not value or value not in supported:
            return None, 0
        return value, confidence

    @staticmethod
    def _sanitize_list(
        values: list[str],
        supported: list[str],
        ambiguities: list[str],
        label: str,
    ) -> list[str]:
        valid = [value for value in values if value in supported]
        invalid = [value for value in values if value not in supported]
        if invalid:
            ambiguities.append(f"Unsupported {label} were ignored: {', '.join(invalid)}.")
        return valid

    @staticmethod
    def _apply_if_confident(value, confidence: float):
        if value is None or confidence < LOW_CONFIDENCE_THRESHOLD:
            return None
        return value

    @staticmethod
    def _apply_list_if_confident(values: list[str], confidence: float) -> list[str]:
        if not values or confidence < LOW_CONFIDENCE_THRESHOLD:
            return []
        return values

    @staticmethod
    def _suggest_if_low(value, confidence: float) -> str | None:
        if value is None or confidence >= LOW_CONFIDENCE_THRESHOLD:
            return None
        return str(value)

    @staticmethod
    def _suggest_budget(value, confidence: float) -> str | None:
        if value is None or confidence >= LOW_CONFIDENCE_THRESHOLD:
            return None
        return str(int(value))

    @staticmethod
    def _suggest_list_if_low(values: list[str], confidence: float) -> str | None:
        if not values or confidence >= LOW_CONFIDENCE_THRESHOLD:
            return None
        return ", ".join(values)

    @staticmethod
    def _suggest_date(parsed_date, applied_date) -> str | None:
        if parsed_date is None or applied_date is not None:
            return None
        return parsed_date.isoformat()

    @staticmethod
    def _is_low_confidence(value, confidence: float) -> bool:
        return bool(value) and confidence < LOW_CONFIDENCE_THRESHOLD
