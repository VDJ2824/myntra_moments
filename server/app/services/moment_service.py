from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status

from app.schemas.catalogue_values import (
    canonical_accessory,
    canonical_category,
    canonical_occasion,
    display_category,
)
from app.schemas.moment import (
    MomentCombinationSnapshot,
    MomentEnvelope,
    MomentItemSnapshot,
    MomentPublic,
    MomentRecreateEnvelope,
    MomentRemixAlternative,
    MomentRemixAlternativesEnvelope,
    MomentRemixContextItem,
    MomentRemixEnvelope,
    MomentRemixSaveRequest,
    MomentStatusUpdateRequest,
)
from app.schemas.recommendation import RecommendationGenerateRequest
from app.utils.product_images import (
    fallback_image_for_product,
    select_primary_product_image,
)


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
            "moments": [await self._serialize_moment(moment) for moment in moments],
        }

    async def get_moment(self, user_id: str, moment_id: str) -> dict:
        moment = await self.moment_repository.find_by_id_for_user(moment_id, user_id)
        if not moment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        return {"moment": await self._serialize_moment(moment)}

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
            "status": "active",
            "pausedAt": None,
            "reactivatedAt": None,
        }
        created = await self.moment_repository.create(document)
        return MomentEnvelope(
            moment=MomentPublic(**(await self._serialize_moment(created))),
            nameSuggestions=name_suggestions,
        ).model_dump(mode="json")

    async def update_moment(self, user_id: str, moment_id: str, payload) -> dict:
        updated = await self.moment_repository.update_name(moment_id, user_id, payload.name)
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        return {"moment": await self._serialize_moment(updated)}

    async def update_status(
        self,
        user_id: str,
        moment_id: str,
        payload: MomentStatusUpdateRequest,
    ) -> dict:
        updated = await self.moment_repository.update_status(moment_id, user_id, payload.status)
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        return {"moment": await self._serialize_moment(updated)}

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

    async def remix_context(self, user_id: str, moment_id: str) -> dict:
        moment = await self.moment_repository.find_by_id_for_user(moment_id, user_id)
        if not moment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")

        user = await self.user_repository.find_by_id(user_id)
        hydrated_moment = await self._serialize_moment(moment)
        draft_summary = self._build_draft_summary(
            hydrated_moment["selectedCombination"]["selectedProducts"]
        )
        remix_items = [
            MomentRemixContextItem(**item) for item in await self._build_remix_items(moment, user)
        ]

        return MomentRemixEnvelope(
            moment=MomentPublic(**hydrated_moment),
            remixItems=remix_items,
            draftSummary=draft_summary,
        ).model_dump(mode="json")

    async def remix_alternatives(
        self,
        user_id: str,
        moment_id: str,
        product_id: str,
        *,
        colour: str | None = None,
        brand: str | None = None,
        max_price: float | None = None,
        category_scope: str = "same-category",
    ) -> dict:
        moment = await self.moment_repository.find_by_id_for_user(moment_id, user_id)
        if not moment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        user = await self.user_repository.find_by_id(user_id)
        original_item = next(
            (
                item
                for item in moment["selectedCombination"]["selectedProducts"]
                if item.get("productId") == product_id
            ),
            None,
        )
        if not original_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Saved product not found.",
            )
        slot_id = self._slot_id(original_item)
        alternatives = await self._build_alternatives(
            moment,
            user,
            original_item,
            colour=colour,
            brand=brand,
            max_price=max_price,
            category_scope=category_scope,
        )
        return MomentRemixAlternativesEnvelope(
            slotId=slot_id,
            categoryScope=category_scope,
            alternatives=[MomentRemixAlternative(**item) for item in alternatives],
        ).model_dump(mode="json")

    async def save_remix(
        self,
        user_id: str,
        moment_id: str,
        payload: MomentRemixSaveRequest,
    ) -> dict:
        if not payload.confirmSave:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Confirm the remix before saving changes.",
            )
        moment = await self.moment_repository.find_by_id_for_user(moment_id, user_id)
        if not moment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        user = await self.user_repository.find_by_id(user_id)
        updates = {item.slotId: item for item in payload.itemUpdates}
        remixed_items = await self._apply_remix_updates(moment, user, updates)
        missing_required = [
            item["role"] for item in remixed_items if item.get("required") and item.get("removed")
        ]
        if missing_required:
            label = display_category(missing_required[0])
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Your look needs a {label} before it can be saved.",
            )
        kept_items = [item for item in remixed_items if not item.get("removed")]
        if not kept_items:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A saved moment must keep at least one product.",
            )
        updated_combination = self._build_updated_combination(moment, kept_items)
        updated = await self.moment_repository.update_combination(
            moment_id,
            user_id,
            selected_combination=updated_combination,
            product_ids=[item["productId"] for item in kept_items],
            selected_skus=[item["selectedSku"] for item in kept_items],
        )
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Moment not found.")
        return {"moment": await self._serialize_moment(updated)}

    async def _serialize_moment(self, document: dict) -> dict:
        payload = {
            **document,
            "id": document.get("_id") or document.get("id"),
        }
        payload.pop("_id", None)
        payload["status"] = payload.get("status", "active")
        hydrated_products = await self._hydrate_selected_products(payload)
        payload["selectedCombination"] = MomentCombinationSnapshot(
            **{
                **payload["selectedCombination"],
                "selectedProducts": [MomentItemSnapshot(**item) for item in hydrated_products],
            }
        ).model_dump(mode="json")
        return MomentPublic(**payload).model_dump(mode="json")

    @staticmethod
    def _moment_item_role(item: dict) -> str:
        return canonical_accessory(item.get("category")) or canonical_category(item.get("category"))

    async def _hydrate_selected_products(self, moment: dict) -> list[dict]:
        selected_products = moment["selectedCombination"]["selectedProducts"]
        product_map = await self._product_map_for_items(selected_products)
        hydrated = []
        for item in selected_products:
            product = product_map.get(item.get("productId"))
            resolved_image = self._resolve_saved_item_image(item, product)
            resolved = {
                **item,
                "image": resolved_image,
                "currentPrice": (
                    product.get("discountedPrice")
                    if product
                    else item.get("priceAtSelection")
                ),
                "currentOriginalPrice": product.get("originalPrice")
                if product
                else item.get("originalPriceAtSelection"),
            }
            hydrated.append(resolved)
        return hydrated

    async def _build_remix_items(self, moment: dict, user: dict | None) -> list[dict]:
        product_map = await self._product_map_for_items(
            moment["selectedCombination"]["selectedProducts"]
        )
        items = []
        for item in moment["selectedCombination"]["selectedProducts"]:
            product = product_map.get(item.get("productId"))
            delivery = await self._delivery_for_item(moment, item, product)
            items.append(
                {
                    "slotId": self._slot_id(item),
                    "sourceProductId": item["productId"],
                    "role": self._moment_item_role(item),
                    "category": item["category"],
                    "currentColour": item["colour"],
                    "availableColours": self._available_colours(product),
                    "required": self._is_required_item(moment, item),
                    "image": self._resolve_saved_item_image(item, product),
                    "productName": item.get("productName"),
                    "brand": item.get("brand"),
                    "size": item.get("size"),
                    "savedPrice": item.get("priceAtSelection"),
                    "currentPrice": (
                        product.get("discountedPrice")
                        if product
                        else item.get("priceAtSelection")
                    ),
                    "originalPrice": product.get("originalPrice")
                    if product
                    else item.get("originalPriceAtSelection"),
                    "estimatedDeliveryDate": delivery.get("estimatedDeliveryDate")
                    if delivery
                    else item.get("estimatedDeliveryDate"),
                    "deliveryStatus": delivery.get("deliveryStatus")
                    if delivery
                    else item.get("deliveryStatus"),
                    "stockState": self._stock_state(product, item.get("selectedSku")),
                }
            )
        return items

    async def _build_alternatives(
        self,
        moment: dict,
        user: dict | None,
        original_item: dict,
        *,
        colour: str | None,
        brand: str | None,
        max_price: float | None,
        category_scope: str,
    ) -> list[dict]:
        products = await self.recommendation_service.product_repository.list_all(active_only=True)
        gender = self.recommendation_service._catalogue_gender_for_user(
            (user or {}).get("gender")
        )
        destination_city = (moment.get("deliveryAddressSnapshot") or {}).get("city")
        required_date = self._coerce_date(moment.get("requiredDate"))
        same_role = self._moment_item_role(original_item)
        current_total = Decimal(str(moment["selectedCombination"]["totalPriceAtSelection"] or 0))
        current_item_price = Decimal(str(original_item.get("priceAtSelection") or 0))
        budget = Decimal(str(moment.get("budget") or 0))
        allowed_categories = self._allowed_categories(original_item, category_scope)
        alternatives: list[dict] = []
        for product in products:
            if product.get("_id") == original_item.get("productId"):
                continue
            if gender and not self.recommendation_service._product_matches_profile_gender(
                product, gender
            ):
                continue
            if not self.recommendation_service._product_matches_occasion(
                product,
                canonical_occasion(moment["occasion"]),
            ):
                continue
            if self._moment_item_role(product) != same_role:
                continue
            if canonical_category(product.get("category")) not in allowed_categories:
                continue
            if brand and product.get("brand") != brand:
                continue
            variant = self._select_variant(product, original_item.get("size"), colour)
            if not variant:
                continue
            delivery = await self._delivery_for_variant(
                product,
                variant["sku"],
                destination_city,
                required_date,
            )
            if delivery["deliveryStatus"] == "CANNOT_ARRIVE_ON_TIME":
                continue
            new_total = current_total - current_item_price + Decimal(
                str(product.get("discountedPrice", 0))
            )
            if budget and new_total > budget:
                continue
            if max_price is not None and product.get("discountedPrice", 0) > max_price:
                continue
            alternatives.append(
                {
                    "productId": product.get("_id") or product["id"],
                    "selectedSku": variant["sku"],
                    "productName": product["name"],
                    "brand": product["brand"],
                    "category": product["category"],
                    "role": same_role,
                    "colour": variant.get("colour") or "",
                    "size": variant.get("size") or original_item.get("size"),
                    "discountedPrice": product["discountedPrice"],
                    "originalPrice": product["originalPrice"],
                    "averageRating": product.get("averageRating", 0),
                    "image": select_primary_product_image(product),
                    "estimatedDeliveryDate": delivery["estimatedDeliveryDate"],
                    "deliveryStatus": delivery["deliveryStatus"],
                    "deltaFromCurrent": (
                        Decimal(str(product["discountedPrice"])) - current_item_price
                    ),
                }
            )
        alternatives.sort(
            key=lambda item: (
                item["deliveryStatus"] != "ARRIVES_ON_TIME",
                abs(item["deltaFromCurrent"]),
                -item["averageRating"],
            )
        )
        return alternatives[:12]

    async def _apply_remix_updates(
        self,
        moment: dict,
        user: dict | None,
        updates: dict,
    ) -> list[dict]:
        product_map = await self._product_map_for_items(
            moment["selectedCombination"]["selectedProducts"]
        )
        remixed_items = []
        for item in moment["selectedCombination"]["selectedProducts"]:
            slot_id = self._slot_id(item)
            update = updates.get(slot_id)
            required = self._is_required_item(moment, item)
            if update and update.action == "remove":
                remixed_items.append(
                    {
                        **item,
                        "slotId": slot_id,
                        "role": self._moment_item_role(item),
                        "required": required,
                        "removed": True,
                    }
                )
                continue
            if update and update.action == "replace":
                replacement = await self._replacement_snapshot(
                    moment,
                    item,
                    update.replacementProductId,
                    update.replacementSku,
                )
                replacement["slotId"] = slot_id
                replacement["role"] = self._moment_item_role(item)
                replacement["required"] = required
                replacement["changed"] = True
                remixed_items.append(replacement)
                continue
            product = product_map.get(item.get("productId"))
            remixed_items.append(
                {
                    **item,
                    "slotId": slot_id,
                    "role": self._moment_item_role(item),
                    "required": required,
                    "removed": False,
                    "image": self._resolve_saved_item_image(item, product),
                }
            )
        return remixed_items

    async def _replacement_snapshot(
        self,
        moment: dict,
        original_item: dict,
        replacement_product_id: str | None,
        replacement_sku: str | None,
    ) -> dict:
        if not replacement_product_id or not replacement_sku:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A replacement product and SKU are required.",
            )
        product = await self.recommendation_service.product_repository.get_by_id(
            replacement_product_id
        )
        if not product or not product.get("isActive", True):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Replacement product not found.",
            )
        variant = next(
            (
                entry
                for entry in product.get("variants", [])
                if entry.get("sku") == replacement_sku
            ),
            None,
        )
        if not variant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Replacement SKU not found.",
            )
        delivery = await self._delivery_for_variant(
            product,
            replacement_sku,
            (moment.get("deliveryAddressSnapshot") or {}).get("city"),
            self._coerce_date(moment.get("requiredDate")),
        )
        if delivery["deliveryStatus"] == "CANNOT_ARRIVE_ON_TIME":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="The replacement item cannot arrive before the required date.",
            )
        return {
            "productId": replacement_product_id,
            "productName": product["name"],
            "slug": product["slug"],
            "brand": product["brand"],
            "category": product["category"],
            "subcategory": product["subcategory"],
            "selectedSku": replacement_sku,
            "size": variant.get("size") or original_item.get("size"),
            "colour": variant.get("colour") or "",
            "image": select_primary_product_image(product),
            "priceAtSelection": product["discountedPrice"],
            "originalPriceAtSelection": product["originalPrice"],
            "sourceCity": delivery["sourceCity"],
            "dispatchHours": delivery["dispatchHours"],
            "estimatedDeliveryDate": delivery["estimatedDeliveryDate"],
            "deliveryStatus": delivery["deliveryStatus"],
            "removed": False,
        }

    def _build_updated_combination(self, moment: dict, items: list[dict]) -> dict:
        total = sum(Decimal(str(item.get("priceAtSelection") or 0)) for item in items)
        original_total = sum(
            Decimal(str(item.get("originalPriceAtSelection") or 0)) for item in items
        )
        delivery_dates = [self._coerce_date(item.get("estimatedDeliveryDate")) for item in items]
        delivery_dates = [value for value in delivery_dates if value is not None]
        latest_arrival = max(delivery_dates) if delivery_dates else None
        statuses = [item.get("deliveryStatus") for item in items]
        overall_status = "DELIVERY_UNKNOWN"
        if statuses:
            if all(status == "ARRIVES_ON_TIME" for status in statuses):
                overall_status = "ARRIVES_ON_TIME"
            elif "CANNOT_ARRIVE_ON_TIME" in statuses:
                overall_status = "CANNOT_ARRIVE_ON_TIME"
            elif "DELIVERY_RISK" in statuses:
                overall_status = "DELIVERY_RISK"
        return {
            **moment["selectedCombination"],
            "selectedProducts": items,
            "totalPriceAtSelection": total,
            "deliveryEstimateSnapshot": {
                "overallEstimatedArrival": latest_arrival,
                "deliveryStatus": overall_status,
                "warnings": [],
            },
            "savingsAtSelection": original_total - total,
        }

    def _build_draft_summary(self, items: list[dict]) -> dict:
        total = sum(Decimal(str(item.get("priceAtSelection") or 0)) for item in items)
        original_total = sum(
            Decimal(str(item.get("originalPriceAtSelection") or 0)) for item in items
        )
        delivery_dates = [self._coerce_date(item.get("estimatedDeliveryDate")) for item in items]
        delivery_dates = [value for value in delivery_dates if value is not None]
        latest_arrival = max(delivery_dates) if delivery_dates else None
        statuses = [item.get("deliveryStatus") for item in items]
        incomplete_roles = [
            item.get("role")
            for item in items
            if item.get("required") and item.get("removed")
        ]
        return {
            "total": total,
            "savings": original_total - total,
            "latestArrival": latest_arrival,
            "deliveryStatus": (
                statuses[0]
                if len(set(statuses)) == 1 and statuses
                else "DELIVERY_UNKNOWN"
            ),
            "isComplete": not incomplete_roles,
            "missingRoles": incomplete_roles,
        }

    async def _product_map_for_items(self, items: list[dict]) -> dict[str, dict]:
        unique_ids = {item.get("productId") for item in items if item.get("productId")}
        if not unique_ids:
            return {}
        products = await self.recommendation_service.product_repository.list_all(active_only=True)
        return {
            product.get("_id") or product.get("id"): product
            for product in products
            if (product.get("_id") or product.get("id")) in unique_ids
        }

    def _resolve_saved_item_image(self, item: dict, product: dict | None) -> dict:
        snapshot = item.get("image")
        if snapshot and (snapshot.get("cardUrl") or snapshot.get("url")):
            return snapshot
        if product:
            return select_primary_product_image(product)
        return fallback_image_for_product(
            {
                "name": item.get("productName"),
                "category": item.get("category"),
                "subcategory": item.get("subcategory"),
            }
        )

    async def _delivery_for_item(self, moment: dict, item: dict, product: dict | None) -> dict:
        if product:
            return await self._delivery_for_variant(
                product,
                item.get("selectedSku"),
                (moment.get("deliveryAddressSnapshot") or {}).get("city"),
                self._coerce_date(moment.get("requiredDate")),
            )
        return {
            "sourceCity": item.get("sourceCity"),
            "dispatchHours": item.get("dispatchHours"),
            "estimatedDeliveryDate": item.get("estimatedDeliveryDate"),
            "deliveryStatus": item.get("deliveryStatus"),
        }

    async def _delivery_for_variant(
        self,
        product: dict,
        sku: str | None,
        destination_city: str | None,
        required_date: date | None,
    ) -> dict:
        if not sku or not destination_city or not required_date:
            return {
                "sourceCity": None,
                "dispatchHours": None,
                "estimatedDeliveryDate": None,
                "deliveryStatus": "DELIVERY_UNKNOWN",
            }
        inventory_map = await self.recommendation_service.inventory_service.map_inventory_by_sku(
            [sku]
        )
        option = await self.recommendation_service.delivery_service.choose_delivery_option(
            inventory_map.get(sku, []),
            destination_city,
            required_date,
        )
        return {
            "sourceCity": option.source_city,
            "dispatchHours": option.dispatch_hours,
            "estimatedDeliveryDate": option.estimated_delivery_date,
            "deliveryStatus": (
                option.delivery_status.value
                if hasattr(option.delivery_status, "value")
                else option.delivery_status
            ),
        }

    @staticmethod
    def _available_colours(product: dict | None) -> list[str]:
        if not product:
            return []
        return sorted(
            {
                variant.get("colour")
                for variant in product.get("variants", [])
                if variant.get("colour")
            }
        )

    def _is_required_item(self, moment: dict, item: dict) -> bool:
        role = self._moment_item_role(item)
        if role == "footwear":
            return True
        if canonical_accessory(item.get("category")):
            return role in {
                canonical_accessory(value) for value in moment.get("accessoryCategories", [])
            }
        return True

    @staticmethod
    def _slot_id(item: dict) -> str:
        return item.get("selectedSku") or item.get("productId")

    @staticmethod
    def _coerce_date(value) -> date | None:
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            try:
                return date.fromisoformat(value[:10])
            except ValueError:
                return None
        return None

    @staticmethod
    def _allowed_categories(item: dict, category_scope: str) -> set[str]:
        category = canonical_category(item.get("category"))
        if category_scope != "compatible-role":
            return {category}
        role = canonical_category(item.get("category"))
        if role in {"t-shirt", "shirt", "top", "formal-shirt"}:
            return {"t-shirt", "shirt", "top", "formal-shirt"}
        return {category}

    def _select_variant(self, product: dict, size: str | None, colour: str | None) -> dict | None:
        for variant in product.get("variants", []):
            if not variant.get("isActive", True):
                continue
            if colour and variant.get("colour") != colour:
                continue
            if not self.recommendation_service._variant_matches_size(product, variant, size):
                continue
            return variant
        return None

    def _stock_state(self, product: dict | None, sku: str | None) -> str:
        if not product or not sku:
            return "Unknown"
        variant = next(
            (item for item in product.get("variants", []) if item.get("sku") == sku),
            None,
        )
        if not variant:
            return "Unknown"
        return "Available"
