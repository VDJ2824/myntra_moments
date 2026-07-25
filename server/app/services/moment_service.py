from __future__ import annotations

from fastapi import HTTPException, status

from app.schemas.moment import (
    MomentCombinationSnapshot,
    MomentEnvelope,
    MomentItemSnapshot,
    MomentPublic,
    MomentRecreateEnvelope,
)
from app.schemas.recommendation import RecommendationGenerateRequest


class MomentService:
    def __init__(
        self,
        moment_repository,
        user_repository,
        recommendation_service,
        ai_service,
    ):
        self.moment_repository = moment_repository
        self.user_repository = user_repository
        self.recommendation_service = recommendation_service
        self.ai_service = ai_service

    async def list_moments(self, user_id: str) -> dict:
        moments = await self.moment_repository.list_by_user(user_id)
        return {
            "moments": [self._serialize_moment(moment) for moment in moments],
        }

    async def get_moment(self, user_id: str, moment_id: str) -> dict:
        moment = await self.moment_repository.find_by_id_for_user(moment_id, user_id)
        if not moment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        return {"moment": self._serialize_moment(moment)}

    async def create_moment(self, user_id: str, payload) -> dict:
        recommendation_payload = payload.preferences
        occasion = await self.recommendation_service._resolve_occasion(recommendation_payload)
        occasion_name = occasion["name"]
        theme_snapshot = {
            "gradientStart": occasion["gradientStart"],
            "gradientEnd": occasion["gradientEnd"],
            "accentColour": occasion["accentColour"],
        }
        recommendation = None
        selected = None
        if payload.selectedCombination:
            selected = payload.selectedCombination.model_dump(mode="json")
            if selected["combinationId"] != payload.selectedCombinationId:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected combination does not match the saved combination ID.",
                )
        else:
            generated = await self.recommendation_service.generate(user_id, recommendation_payload)
            recommendation = generated["recommendation"]
            selected = next(
                (
                    combination
                    for combination in recommendation.get("combinations", [])
                    if combination["combinationId"] == payload.selectedCombinationId
                ),
                None,
            )
        if not selected:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected combination is no longer valid.",
            )

        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        address_snapshot = next(
            (
                address
                for address in user.get("addresses", [])
                if address.get("id") == recommendation_payload.deliveryAddressId
            ),
            None,
        )
        if not address_snapshot:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected delivery address was not found for this user.",
            )

        name_suggestions = []
        if payload.requestNameSuggestions:
            name_suggestions = await self.ai_service.suggest_moment_names(
                occasion_name,
                recommendation_payload.preferredColours,
                recommendation_payload.styleKeywords,
            )
        moment_name = (
            payload.name
            or (name_suggestions[0] if name_suggestions else None)
            or f"{occasion_name} Moment"
        )

        document = {
            "userId": user_id,
            "name": moment_name,
            "occasion": occasion_name,
            "requiredDate": recommendation_payload.requiredDate,
            "budget": recommendation_payload.resolved_budget,
            "preferredColours": recommendation_payload.preferredColours,
            "requiredColours": recommendation_payload.requiredColours,
            "avoidedColours": recommendation_payload.avoidedColours,
            "accessoryCategories": recommendation_payload.accessoryCategories,
            "size": recommendation_payload.size,
            "styleKeywords": recommendation_payload.styleKeywords,
            "deliveryAddressSnapshot": address_snapshot,
            "selectedCombination": {
                "combinationId": selected["combinationId"],
                "resultLabel": selected["resultLabel"],
                "selectedProducts": [
                    {
                        **item,
                        "priceAtSelection": item["discountedPrice"],
                        "originalPriceAtSelection": item["originalPrice"],
                    }
                    for item in selected["selectedProducts"]
                ],
                "totalPriceAtSelection": selected["finalTotal"],
                "scoreSnapshot": {
                    "deterministicScore": selected["deterministicScore"],
                    "aiCompatibilityScore": selected.get("aiCompatibilityScore"),
                    "finalScore": selected["finalScore"],
                    "scoreBreakdown": selected["scoreBreakdown"],
                },
                "explanationSnapshot": selected["matchExplanation"],
                "deliveryEstimateSnapshot": {
                    "overallEstimatedArrival": selected["overallEstimatedArrival"],
                    "deliveryStatus": selected["deliveryStatus"],
                    "warnings": selected.get("warnings", []),
                },
            },
            "productIds": [item["productId"] for item in selected["selectedProducts"]],
            "selectedSkus": [item["selectedSku"] for item in selected["selectedProducts"]],
            "themeSnapshot": recommendation["theme"] if recommendation else theme_snapshot,
        }
        created = await self.moment_repository.create(document)
        return MomentEnvelope(
            moment=MomentPublic(**self._serialize_moment(created)),
            nameSuggestions=name_suggestions,
        ).model_dump(mode="json")

    async def update_moment(self, user_id: str, moment_id: str, payload) -> dict:
        updated = await self.moment_repository.update_name(moment_id, user_id, payload.name)
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        return {"moment": self._serialize_moment(updated)}

    async def delete_moment(self, user_id: str, moment_id: str) -> None:
        existing = await self.moment_repository.find_by_id_for_user(moment_id, user_id)
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        await self.moment_repository.delete(moment_id, user_id)

    async def recreate_moment(self, user_id: str, moment_id: str) -> dict:
        moment = await self.moment_repository.find_by_id_for_user(moment_id, user_id)
        if not moment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")

        address_id = moment["deliveryAddressSnapshot"].get("id")
        user = await self.user_repository.find_by_id(user_id)
        warnings: list[str] = []
        current_address = next(
            (address for address in user.get("addresses", []) if address.get("id") == address_id),
            None,
        )
        if not current_address:
            current_address = next(
                (
                    address
                    for address in user.get("addresses", [])
                    if address.get("id") == user.get("defaultAddressId")
                ),
                None,
            )
            if current_address:
                warnings.append(
                    "The original saved address is no longer on this profile, so the default "
                    "address was used for recreation."
                )
                address_id = current_address["id"]

        if not address_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No delivery address is available to recreate this moment.",
            )

        recommendation = await self.recommendation_service.generate(
            user_id,
            RecommendationGenerateRequest.model_validate(
                {
                    "occasion": moment["occasion"],
                    "requiredDate": moment["requiredDate"],
                    "budget": moment["budget"],
                    "preferredColours": moment.get("preferredColours", []),
                    "requiredColours": moment.get("requiredColours", []),
                    "avoidedColours": moment.get("avoidedColours", []),
                    "accessoryCategories": moment.get("accessoryCategories", []),
                    "size": moment["size"],
                    "deliveryAddressId": address_id,
                    "styleKeywords": moment.get("styleKeywords", []),
                    "colourFamilies": [],
                    "title": moment["name"],
                    "styleDescription": None,
                }
            ),
        )
        return MomentRecreateEnvelope(
            recommendation=recommendation["recommendation"],
            warnings=warnings,
        ).model_dump(mode="json")

    @staticmethod
    def _serialize_moment(document: dict) -> dict:
        payload = {
            **document,
            "id": document.get("_id") or document.get("id"),
        }
        payload.pop("_id", None)
        payload["selectedCombination"] = MomentCombinationSnapshot(
            **{
                **payload["selectedCombination"],
                "selectedProducts": [
                    MomentItemSnapshot(**item)
                    for item in payload["selectedCombination"]["selectedProducts"]
                ],
            }
        ).model_dump(mode="json")
        return MomentPublic(**payload).model_dump(mode="json")
