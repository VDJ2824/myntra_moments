from __future__ import annotations

from app.schemas.recommendation import RecommendationGenerateRequest


class RecommendationAssistantService:
    def __init__(self, ai_service, recommendation_service):
        self.ai_service = ai_service
        self.recommendation_service = recommendation_service

    async def modify_recommendation(self, user_id: str, payload) -> dict:
        parsed = await self.ai_service.modify_recommendation(payload)
        preferences = payload.basePreferences.model_dump(mode="python")

        for action in parsed["actions"]:
            action_type = action["action"]
            if action_type == "add_accessory" and action.get("targetCategory"):
                preferences["accessoryCategories"] = self._merge_unique(
                    preferences.get("accessoryCategories", []),
                    [action["targetCategory"]],
                )
            elif action_type in {"remove_accessory", "remove_category"} and action.get(
                "targetCategory"
            ):
                preferences["accessoryCategories"] = [
                    item
                    for item in preferences.get("accessoryCategories", [])
                    if item != action["targetCategory"]
                ]
            elif action_type == "replace_category" and action.get("targetCategory"):
                preferences["accessoryCategories"] = self._merge_unique(
                    [
                        item
                        for item in preferences.get("accessoryCategories", [])
                        if item != action["targetCategory"]
                    ],
                    [action["targetCategory"]],
                )
            elif action_type == "prefer_colours":
                preferences["preferredColours"] = self._merge_unique(
                    preferences.get("preferredColours", []),
                    action.get("colourPreferences", []),
                )
            elif action_type == "avoid_colours":
                preferences["avoidedColours"] = self._merge_unique(
                    preferences.get("avoidedColours", []),
                    action.get("colourPreferences", []),
                )
            elif action_type == "change_style":
                preferences["styleKeywords"] = self._merge_unique(
                    preferences.get("styleKeywords", []),
                    action.get("styleKeywords", []),
                )
            elif action_type == "reduce_budget":
                delta = max(action.get("budgetDelta") or 0, 0)
                current_budget = float(
                    preferences.get("maximumBudget") or preferences.get("budget") or 0
                )
                next_budget = max(current_budget - delta, 500)
                preferences["maximumBudget"] = next_budget
                preferences["budget"] = next_budget
            elif action_type == "increase_formality":
                preferences["styleKeywords"] = self._merge_unique(
                    preferences.get("styleKeywords", []),
                    ["formal", "elegant"],
                )
            elif action_type == "decrease_formality":
                preferences["styleKeywords"] = self._merge_unique(
                    preferences.get("styleKeywords", []),
                    ["casual", "comfortable"],
                )
            elif action_type == "keep_product":
                matched = next(
                    (
                        item
                        for item in payload.currentSelection
                        if item.productName == action.get("targetProductName")
                    ),
                    None,
                )
                if matched:
                    preferences["requiredColours"] = self._merge_unique(
                        preferences.get("requiredColours", []),
                        [matched.colour],
                    )

        validated = RecommendationGenerateRequest.model_validate(preferences)
        recommendation = await self.recommendation_service.generate(user_id, validated)
        if any(action["action"] == "prioritize_delivery" for action in parsed["actions"]):
            combinations = recommendation["recommendation"].get("combinations", [])
            recommendation["recommendation"]["combinations"] = sorted(
                combinations,
                key=lambda item: (
                    item.get("overallEstimatedArrival") or "9999-12-31",
                    -item["finalScore"],
                ),
            )
        parsed["recommendation"] = recommendation["recommendation"]
        return parsed

    @staticmethod
    def _merge_unique(existing: list[str], incoming: list[str]) -> list[str]:
        result: list[str] = []
        for value in [*existing, *incoming]:
            if value and value not in result:
                result.append(value)
        return result
