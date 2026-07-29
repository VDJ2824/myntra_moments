from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from itertools import product as cartesian_product
from pathlib import Path

from fastapi import HTTPException, status

from app.ai.schemas import (
    AICandidateInput,
    AICandidateScoreRequest,
    AIMomentBriefRequest,
)
from app.core.colour_harmony import colour_family, harmonises_with_preference, is_neutral_colour
from app.core.dates import current_ist_date
from app.schemas.catalogue_values import (
    CATEGORY_SLUGS,
    canonical_category,
    canonical_colour_family,
    canonical_occasion,
    display_category,
    display_occasion,
)
from app.schemas.recommendation import (
    DeliveryStatus,
    RecommendationCombination,
    RecommendationResult,
    RecommendationScoreBreakdown,
    RecommendationSelectedItem,
    RecommendationStyleBrief,
    RecommendationSuggestion,
    RecommendationWeights,
)

logger = logging.getLogger("myntra_moments.recommendations")

ROOT_DIR = Path(__file__).resolve().parents[3]
SEED_DIR = ROOT_DIR / "seed"
PAISE_MULTIPLIER = Decimal("100")
ZERO_DECIMAL = Decimal("0")
MAX_COMBINATIONS = 6
RANKING_WEIGHTS = RecommendationWeights(
    occasionMatch=25,
    colourMatch=20,
    rating=10,
    deliverySuitability=15,
    budgetUtilisation=10,
    accessoryCompleteness=15,
    aiCompatibility=25,
)
DETERMINISTIC_WEIGHTS = {
    "occasion": Decimal("0.25"),
    "colour": Decimal("0.20"),
    "accessories": Decimal("0.15"),
    "delivery": Decimal("0.15"),
    "ratings": Decimal("0.10"),
    "budget": Decimal("0.10"),
    "style": Decimal("0.05"),
}
RESULT_LABELS = [
    "Best Match",
    "Fastest Delivery",
    "Best Rated",
    "Best Value",
    "Colour Favourite",
    "Alternative Style",
]
ACCESSORY_KEYWORD_MAP = {
    "footwear": {
        "footwear",
        "shoes",
        "sandals",
        "heels",
        "sneakers",
        "mojari",
        "mojaris",
        "loafer",
        "loafers",
    },
    "handbag": {"handbag", "handbags", "bags", "purse", "purses"},
    "backpack": {"backpack", "backpacks"},
    "jewellery": {
        "jewellery",
        "jewelry",
        "necklace",
        "necklaces",
        "earrings",
        "bracelet",
        "brooch",
        "brooches",
    },
    "watch": {"watch", "watches"},
    "belt": {"belt", "belts"},
    "tie": {"tie", "ties"},
    "laptop-bag": {"laptop-bag", "laptop bag", "laptop bags", "briefcase", "work bag"},
    "sunglasses": {"sunglasses", "glasses"},
    "scarf": {"scarf", "scarves"},
    "trolley-bag": {"trolley-bag", "trolley bag", "trolley bags"},
}
TOP_CATEGORIES = {"shirt", "formal-shirt", "t-shirt", "kurta", "top"}
BOTTOM_CATEGORIES = {"trousers", "jeans", "skirt", "shorts"}
SINGLE_PIECE_CATEGORIES = {
    "dress",
    "formal-dress",
    "gown",
    "saree",
    "lehenga",
    "kurta-set",
    "sherwani",
    "indo-western-set",
    "ethnic-dress",
}
LAYER_CATEGORIES = {"jacket"}
OCCASION_FORMALITY = {
    "Vacation": "low",
    "Casual": "low",
    "Date Night": "semi-formal",
    "College Fest": "medium",
    "Wedding": "high",
    "Interview": "formal",
}
RELAXATION_LABELS = {
    1: "Exact colours, accessories, and on-time delivery",
    2: "Harmonising colours with requested accessories",
    3: "Neutral accessories where exact colour was unavailable",
    4: "Best available requested accessories",
    5: "Budget-valid deliverable catalogue match",
}
FORMALITY_SCORE = {
    "low": 35,
    "smart casual": 55,
    "medium": 60,
    "semi-formal": 78,
    "formal": 92,
    "high": 90,
}
DEFAULT_OCCASION_THEMES = {
    "interview": {
        "id": "occasion-interview",
        "name": "Interview",
        "slug": "interview",
        "gradientStart": "#1B365D",
        "gradientEnd": "#5C7AEA",
        "accentColour": "#C4D7FF",
    },
    "vacation": {
        "id": "occasion-vacation",
        "name": "Vacation",
        "slug": "vacation",
        "gradientStart": "#FFB347",
        "gradientEnd": "#FF6F61",
        "accentColour": "#FFF0D9",
    },
    "wedding": {
        "id": "occasion-wedding",
        "name": "Wedding",
        "slug": "wedding",
        "gradientStart": "#8E2DE2",
        "gradientEnd": "#E94057",
        "accentColour": "#FFD1DC",
    },
    "fest": {
        "id": "occasion-fest",
        "name": "College Fest",
        "slug": "fest",
        "gradientStart": "#FF6B6B",
        "gradientEnd": "#A044FF",
        "accentColour": "#FFE3F1",
    },
    "date-night": {
        "id": "occasion-date-night",
        "name": "Date Night",
        "slug": "date-night",
        "gradientStart": "#0F2027",
        "gradientEnd": "#D4145A",
        "accentColour": "#F9D3E3",
    },
    "casual": {
        "id": "occasion-casual",
        "name": "Casual",
        "slug": "casual",
        "gradientStart": "#56CCF2",
        "gradientEnd": "#2F80ED",
        "accentColour": "#D8F1FF",
    },
}


@dataclass
class CandidateItem:
    key: str
    product: dict
    variant: dict
    price: Decimal
    original_price: Decimal
    delivery: object
    accessory_category: str | None
    is_accessory: bool
    deterministic_colour_score: int
    deterministic_occasion_score: int
    brief_alignment_score: int


class RecommendationService:
    def __init__(
        self,
        product_repository,
        occasion_repository,
        user_repository,
        product_service,
        inventory_service,
        delivery_service,
        ai_service,
    ):
        self.product_repository = product_repository
        self.occasion_repository = occasion_repository
        self.user_repository = user_repository
        self.product_service = product_service
        self.inventory_service = inventory_service
        self.delivery_service = delivery_service
        self.ai_service = ai_service

    async def generate(self, user_id: str, payload) -> dict:
        user = await self.user_repository.find_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

        budget_limit = payload.resolved_budget
        occasion = await self._resolve_occasion(payload)
        occasion_name = occasion["name"]
        occasion_slug = canonical_occasion(occasion.get("slug") or occasion_name)

        destination_address = self._resolve_destination_address(user, payload.deliveryAddressId)
        if not destination_address:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Add a delivery address before generating a moment.",
            )
        if payload.requiredDate < current_ist_date():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Required date cannot be in the past.",
            )
        catalogue_products = await self.product_repository.list_all(active_only=True)
        using_seed_catalogue = False
        if not catalogue_products and self._development_seed_fallback_enabled():
            catalogue_products = self._load_seed_products()
            using_seed_catalogue = bool(catalogue_products)

        active_product_count = len(catalogue_products)
        total_product_count = await self._count_products(active_only=False)
        if using_seed_catalogue:
            total_product_count = len(catalogue_products)

        profile_gender = self._catalogue_gender_for_user(user.get("gender"))
        if not profile_gender:
            suggestion = RecommendationSuggestion(
                type="profile",
                action="CHANGE_PROFILE",
                label="Complete Profile",
                message="Complete your profile gender to receive personalised recommendations.",
                evidence=(
                    "Your profile gender is required to keep Men and Women catalogue "
                    "recommendations separate."
                ),
            )
            return self._no_result_response(
                payload,
                occasion,
                occasion_name,
                "MISSING_PROFILE_GENDER",
                {
                    "totalProducts": active_product_count,
                    "activeProducts": active_product_count,
                    "occasionProducts": 0,
                    "genderMatchedProducts": 0,
                    "sizeMatchedVariants": 0,
                    "stockMatchedVariants": 0,
                    "budgetValidCombinations": 0,
                },
                [suggestion],
            )
        occasion_products = [
            item
            for item in catalogue_products
            if self._is_valid_product(item)
            and self._product_matches_occasion(item, occasion_slug)
            and item.get("isActive", True)
        ]
        matching_products = [
            item
            for item in occasion_products
            if self._product_matches_profile_gender(item, profile_gender)
        ]
        stage_counts = {
            "totalProducts": total_product_count,
            "activeProducts": active_product_count,
            "occasionProducts": len(occasion_products),
            "genderMatchedProducts": len(matching_products),
            "sizeMatchedVariants": self._count_size_matched_variants(
                matching_products,
                payload.size,
            ),
            "stockMatchedVariants": 0,
            "budgetValidCombinations": 0,
        }
        self._log_diagnostics(
            payload,
            occasion_slug,
            stage_counts,
            destination_address.get("city", ""),
        )
        if not matching_products:
            reason_code = (
                "NO_GENDER_PRODUCTS"
                if occasion_products and profile_gender
                else "NO_OCCASION_PRODUCTS"
            )
            suggestion = RecommendationSuggestion(
                type="profile" if reason_code == "NO_GENDER_PRODUCTS" else "occasion",
                action="CHANGE_PROFILE" if reason_code == "NO_GENDER_PRODUCTS" else "CHANGE_MOMENT",
                label="Update Profile" if reason_code == "NO_GENDER_PRODUCTS" else "Change Moment",
                message=(
                    f"No {profile_gender.lower()} products are currently stocked for "
                    f"{display_occasion(occasion_slug)}."
                    if reason_code == "NO_GENDER_PRODUCTS"
                    else (
                        f"{display_occasion(occasion_slug)} outfits are being added to "
                        "the catalogue. "
                        "Try Wedding or Interview for complete recommendations right now."
                    )
                ),
            )
            return self._no_result_response(
                payload,
                occasion,
                occasion_name,
                reason_code,
                stage_counts,
                [suggestion],
            )

        sku_list = [
            variant["sku"]
            for item in matching_products
            for variant in item.get("variants", [])
            if variant.get("isActive", True)
        ]
        inventory_map = (
            self._load_seed_inventory_map(sku_list)
            if using_seed_catalogue
            else await self.inventory_service.map_inventory_by_sku(sku_list)
        )
        stage_counts["stockMatchedVariants"] = self._count_stock_matched_variants(
            matching_products,
            inventory_map,
            payload.size,
        )

        style_brief_payload = AIMomentBriefRequest(
            occasion=occasion_name,
            requiredDate=payload.requiredDate,
            budget=float(budget_limit),
            preferredColours=payload.preferredColours,
            avoidedColours=payload.avoidedColours,
            accessoryCategories=payload.accessoryCategories,
            styleKeywords=payload.styleKeywords,
            colourFamilies=payload.colourFamilies,
            size=payload.size,
            destinationCity=destination_address.get("city"),
        )
        style_brief = await self._create_style_brief(style_brief_payload)

        item_candidates = await self._build_item_candidates(
            matching_products,
            inventory_map,
            destination_address.get("city", ""),
            payload,
            occasion_name,
            style_brief,
        )

        clothing_candidates = [item for item in item_candidates if not item.is_accessory]
        accessory_candidates = [item for item in item_candidates if item.is_accessory]
        if not clothing_candidates:
            reason_code = self._reason_for_no_clothing(stage_counts)
            suggestions = self._no_result_suggestions(payload, item_candidates, matching_products)
            return self._no_result_response(
                payload,
                occasion,
                occasion_name,
                reason_code,
                stage_counts,
                suggestions,
            )

        combinations = self._build_combinations(
            clothing_candidates,
            accessory_candidates,
            payload,
            budget_limit,
            style_brief,
        )
        stage_counts["budgetValidCombinations"] = len(combinations)
        self._log_diagnostics(
            payload,
            occasion_slug,
            stage_counts,
            destination_address.get("city", ""),
        )
        if not combinations:
            suggestions = self._no_result_suggestions(payload, item_candidates, matching_products)
            return self._no_result_response(
                payload,
                occasion,
                occasion_name,
                "BUDGET_TOO_LOW",
                stage_counts,
                suggestions,
            )

        ai_used_fallback, ai_score_map = await self._score_with_ai(
            combinations,
            payload,
            occasion_name,
            budget_limit,
            style_brief,
        )
        scored = []
        for combo in combinations:
            ai_score = ai_score_map.get(combo["id"])
            scored.append(
                self._score_combination(
                    combo,
                    payload,
                    ai_score,
                    occasion_name,
                    budget_limit,
                    style_brief,
                )
            )
        ranked = self._rank_combinations(scored, payload)
        if not ranked:
            suggestions = self._no_result_suggestions(payload, item_candidates, matching_products)
            return self._no_result_response(
                payload,
                occasion,
                occasion_name,
                "NO_VALID_TEMPLATE",
                stage_counts,
                suggestions,
            )

        title = payload.title or f"{occasion_name} Moment"
        summary = self._build_result_summary(
            ranked[0],
            destination_address.get("city", ""),
            payload,
            occasion_name,
            style_brief,
        )
        result = RecommendationResult(
            title=title,
            summary=summary,
            theme={
                "gradientStart": occasion["gradientStart"],
                "gradientEnd": occasion["gradientEnd"],
                "accentColour": occasion["accentColour"],
            },
            deliveryAddressId=destination_address["id"],
            styleBrief=style_brief,
            combinations=[entry["response"] for entry in ranked[:MAX_COMBINATIONS]],
            usedFallbackScoring=ai_used_fallback or style_brief.usedFallback,
            rankingWeights=RANKING_WEIGHTS,
            noResultSuggestions=[],
            stageCounts=stage_counts,
            warnings=self._collect_global_warnings(ranked),
            generatedAt=datetime.now(UTC),
        )
        return {"recommendation": result.model_dump(mode="json")}

    async def _build_item_candidates(
        self,
        matching_products: list[dict],
        inventory_map: dict[str, list[dict]],
        destination_city: str,
        payload,
        occasion_name: str,
        style_brief: RecommendationStyleBrief,
    ) -> list[CandidateItem]:
        candidates: list[CandidateItem] = []
        for item in matching_products:
            is_accessory = self._is_accessory(item)
            for variant in item.get("variants", []):
                if not variant.get("isActive", True) or not self._variant_matches_size(
                    item,
                    variant,
                    payload.size,
                ):
                    continue
                if payload.requiredColours and variant.get("colour") not in payload.requiredColours:
                    continue
                if variant.get("colour") in payload.avoidedColours:
                    continue
                delivery = await self.delivery_service.choose_delivery_option(
                    inventory_map.get(variant["sku"], []),
                    destination_city,
                    payload.requiredDate,
                )
                if delivery.source_city is None:
                    continue
                candidates.append(
                    CandidateItem(
                        key=f"{item['id']}::{variant['sku']}",
                        product=item,
                        variant=variant,
                        price=self._to_decimal(item["discountedPrice"]),
                        original_price=self._to_decimal(item["originalPrice"]),
                        delivery=delivery,
                        accessory_category=self._accessory_category(item),
                        is_accessory=is_accessory,
                        deterministic_colour_score=self._colour_score(variant, payload),
                        deterministic_occasion_score=self._occasion_score(
                            item,
                            occasion_name,
                        ),
                        brief_alignment_score=self._brief_alignment_score(
                            item,
                            variant,
                            payload,
                            style_brief,
                        ),
                    )
                )
        return candidates

    def _build_combinations(
        self,
        clothing_candidates: list[CandidateItem],
        accessory_candidates: list[CandidateItem],
        payload,
        budget_limit: Decimal,
        style_brief: RecommendationStyleBrief,
    ) -> list[dict]:
        ranked_clothing = sorted(
            clothing_candidates,
            key=lambda item: (
                self._colour_preference_rank(item, payload),
                item.deterministic_colour_score,
                item.brief_alignment_score,
                item.deterministic_occasion_score,
                item.product.get("averageRating", 0),
                -float(item.price),
            ),
            reverse=True,
        )
        apparel_groups = self._build_apparel_groups(ranked_clothing, payload, budget_limit)
        if self._prefers_layered_outfit(payload):
            apparel_groups = sorted(
                apparel_groups,
                key=lambda group: self._has_layer_item(group),
                reverse=True,
            )
        accessory_by_category: dict[str, list[CandidateItem]] = {}
        for item in accessory_candidates:
            if item.accessory_category:
                accessory_by_category.setdefault(item.accessory_category, []).append(item)

        requested_categories = payload.accessoryCategories
        combinations: list[dict] = []
        seen_signatures: set[tuple[str, ...]] = set()
        for pass_number in range(1, 6):
            clothing_for_pass = self._filter_items_for_pass(
                apparel_groups,
                payload,
                pass_number,
            )
            accessory_options = self._accessory_options_for_pass(
                accessory_by_category,
                requested_categories,
                payload,
                pass_number,
            )
            accessory_groups = [()]
            if accessory_options:
                accessory_groups = cartesian_product(*accessory_options)

            for apparel_items in clothing_for_pass:
                for accessory_group in accessory_groups:
                    selected_items = list(apparel_items)
                    missing_categories: list[str] = []
                    warnings: list[str] = []
                    for category, accessory in zip(
                        requested_categories,
                        accessory_group,
                        strict=False,
                    ):
                        if accessory is None:
                            missing_categories.append(category)
                            continue
                        selected_skus = {entry.variant["sku"] for entry in selected_items}
                        if accessory.variant["sku"] in selected_skus:
                            continue
                        selected_items.append(accessory)

                    if pass_number <= 3 and missing_categories:
                        continue

                    final_total = sum((entry.price for entry in selected_items), start=ZERO_DECIMAL)
                    if final_total > budget_limit:
                        continue
                    if pass_number <= 4 and any(
                        entry.delivery.delivery_status == DeliveryStatus.CANNOT_ARRIVE_ON_TIME
                        for entry in selected_items
                    ):
                        continue
                    signature = tuple(sorted(entry.variant["sku"] for entry in selected_items))
                    if signature in seen_signatures:
                        continue
                    seen_signatures.add(signature)
                    if missing_categories:
                        warnings.append(
                            "Some requested accessory categories could not be fulfilled "
                            "from current stock."
                        )
                    if any(
                        entry.delivery.delivery_status == DeliveryStatus.CANNOT_ARRIVE_ON_TIME
                        for entry in selected_items
                    ):
                        warnings.append("One or more pieces may arrive after your required date.")
                    combinations.append(
                        {
                            "id": f"combo-{len(combinations) + 1}",
                            "items": selected_items,
                            "warnings": warnings,
                            "missingAccessoryCategories": missing_categories,
                            "briefAlignmentScore": round(
                                sum(entry.brief_alignment_score for entry in selected_items)
                                / len(selected_items)
                            ),
                            "relaxationPass": pass_number,
                            "relaxationLabel": RELAXATION_LABELS[pass_number],
                        }
                    )
                    if len(combinations) >= MAX_COMBINATIONS * 3:
                        break
                if len(combinations) >= MAX_COMBINATIONS * 3:
                    break
            if len(combinations) >= MAX_COMBINATIONS:
                break

        return combinations

    def _filter_items_for_pass(
        self,
        apparel_groups: list[list[CandidateItem]],
        payload,
        pass_number: int,
    ) -> list[list[CandidateItem]]:
        if pass_number >= 4:
            return apparel_groups

        preferred_colours = set(payload.preferredColours)
        if not preferred_colours:
            return apparel_groups

        filtered = [
            group
            for group in apparel_groups
            if any(
                self._matches_preferred_colour(entry.variant, preferred_colours) for entry in group
            )
        ]
        return filtered or apparel_groups

    def _accessory_options_for_pass(
        self,
        accessory_by_category: dict[str, list[CandidateItem]],
        requested_categories: list[str],
        payload,
        pass_number: int,
    ) -> list[list[CandidateItem | None]]:
        options: list[list[CandidateItem | None]] = []
        preferred_colours = set(payload.preferredColours)
        for category in requested_categories:
            ranked_options = sorted(
                accessory_by_category.get(category, []),
                key=lambda item: (
                    self._colour_preference_rank(item, payload),
                    item.deterministic_colour_score,
                    item.brief_alignment_score,
                    item.product.get("averageRating", 0),
                    -float(item.price),
                ),
                reverse=True,
            )
            if pass_number == 1 and preferred_colours:
                exact = [
                    item
                    for item in ranked_options
                    if self._matches_preferred_colour(item.variant, preferred_colours)
                ]
                ranked_options = exact or ranked_options
            if pass_number in {2, 3}:
                ranked_options = sorted(
                    ranked_options,
                    key=lambda item: (
                        self._is_neutral_or_harmonising(item.variant),
                        item.deterministic_colour_score,
                    ),
                    reverse=True,
                )
            ranked_options = ranked_options[:2]
            if pass_number <= 3:
                options.append(ranked_options or [None])
            else:
                options.append(ranked_options[:2] + [None])
        return options

    def _build_apparel_groups(
        self,
        clothing_candidates: list[CandidateItem],
        payload,
        budget_limit: Decimal,
    ) -> list[list[CandidateItem]]:
        single_piece_candidates = [
            item
            for item in clothing_candidates
            if canonical_category(item.product.get("category")) in SINGLE_PIECE_CATEGORIES
        ][:6]
        top_candidates = [
            item
            for item in clothing_candidates
            if canonical_category(item.product.get("category")) in TOP_CATEGORIES
        ][:6]
        bottom_candidates = [
            item
            for item in clothing_candidates
            if canonical_category(item.product.get("category")) in BOTTOM_CATEGORIES
        ][:6]
        layer_candidates = [
            item
            for item in clothing_candidates
            if canonical_category(item.product.get("category")) in LAYER_CATEGORIES
        ][:4]

        outfits: list[list[CandidateItem]] = []
        seen_signatures: set[tuple[str, ...]] = set()

        def add_outfit(items: list[CandidateItem]) -> None:
            total = sum((entry.price for entry in items), start=ZERO_DECIMAL)
            if total > budget_limit:
                return
            signature = tuple(sorted(entry.variant["sku"] for entry in items))
            if signature in seen_signatures:
                return
            seen_signatures.add(signature)
            outfits.append(items)

        for piece in single_piece_candidates:
            add_outfit([piece])
            for layer in layer_candidates:
                if layer.product["id"] == piece.product["id"]:
                    continue
                if layer.price + piece.price > budget_limit:
                    continue
                add_outfit([piece, layer])

        for top in top_candidates:
            compatible_bottoms = sorted(
                [
                    bottom
                    for bottom in bottom_candidates
                    if bottom.product["id"] != top.product["id"]
                ],
                key=lambda item: (
                    self._pairing_score(top, item, payload),
                    item.product.get("averageRating", 0),
                    -float(item.price),
                ),
                reverse=True,
            )[:4]
            for bottom in compatible_bottoms:
                base_items = [top, bottom]
                add_outfit(base_items)
                for layer in layer_candidates:
                    layer_signature_ids = {entry.product["id"] for entry in base_items}
                    if layer.product["id"] in layer_signature_ids:
                        continue
                    if (
                        sum((entry.price for entry in [*base_items, layer]), start=ZERO_DECIMAL)
                        > budget_limit
                    ):
                        continue
                    add_outfit([*base_items, layer])

        if not outfits:
            fallback_items = [[item] for item in clothing_candidates[:6]]
            return fallback_items

        return outfits[:10]

    def _pairing_score(
        self,
        top: CandidateItem,
        bottom: CandidateItem,
        payload,
    ) -> tuple[int, int, int]:
        colour_bonus = 18
        if top.variant.get("colour") == bottom.variant.get("colour"):
            colour_bonus -= 10
        if top.variant.get("colour") in payload.preferredColours:
            colour_bonus += 10
        if bottom.variant.get("colour") in payload.preferredColours:
            colour_bonus += 10
        style_overlap = len(
            set(top.product.get("styles", [])).intersection(bottom.product.get("styles", []))
        )
        formality_gap = abs(
            FORMALITY_SCORE.get(top.product.get("formalityLevel", "").lower(), 60)
            - FORMALITY_SCORE.get(bottom.product.get("formalityLevel", "").lower(), 60)
        )
        return (
            colour_bonus,
            round((top.brief_alignment_score + bottom.brief_alignment_score) / 2),
            style_overlap * 12,
            -formality_gap,
        )

    async def _score_with_ai(
        self,
        combinations: list[dict],
        payload,
        occasion_name: str,
        budget_limit: Decimal,
        style_brief: RecommendationStyleBrief,
    ) -> tuple[bool, dict[str, dict]]:
        ai_candidates: list[AICandidateInput] = []
        for combo in combinations[:8]:
            total = sum((entry.price for entry in combo["items"]), start=ZERO_DECIMAL)
            ai_candidates.append(
                AICandidateInput(
                    candidateId=combo["id"],
                    deterministicScore=self._base_deterministic_score(combo, payload),
                    occasion=occasion_name,
                    colours=[entry.variant.get("colour", "") for entry in combo["items"]],
                    styleTags=self._unique_values(
                        tag for entry in combo["items"] for tag in entry.product.get("styles", [])
                    ),
                    patterns=self._unique_values(
                        pattern
                        for entry in combo["items"]
                        for pattern in entry.product.get("patterns", [])
                    ),
                    materials=self._unique_values(
                        material
                        for entry in combo["items"]
                        for material in entry.product.get("materials", [])
                    ),
                    formalityLevels=self._unique_values(
                        entry.product.get("formalityLevel", "") for entry in combo["items"]
                    ),
                    accessoryCategories=self._unique_values(
                        entry.accessory_category
                        for entry in combo["items"]
                        if entry.accessory_category
                    ),
                    preferredColours=payload.preferredColours,
                    requiredColours=payload.requiredColours,
                    avoidedColours=payload.avoidedColours,
                    requestedAccessories=payload.accessoryCategories,
                    styleKeywords=self._unique_values(
                        [
                            *payload.styleKeywords,
                            *style_brief.styleKeywords,
                            *style_brief.searchTags,
                        ]
                    ),
                    budgetRemainingPaise=self._to_paise(budget_limit - total),
                )
            )

        ai_scores = await self.ai_service.score_candidates(
            AICandidateScoreRequest(
                occasion=occasion_name,
                candidates=ai_candidates,
            )
        )
        score_map = {
            entry.candidateId: entry.model_dump(mode="python") for entry in ai_scores.scores
        }
        return ai_scores.usedFallback, score_map

    def _score_combination(
        self,
        combo: dict,
        payload,
        ai_score: dict | None,
        occasion_name: str,
        budget_limit: Decimal,
        style_brief: RecommendationStyleBrief,
    ) -> dict:
        items = combo["items"]
        final_total = sum((entry.price for entry in items), start=ZERO_DECIMAL)
        original_total = sum((entry.original_price for entry in items), start=ZERO_DECIMAL)
        amount_remaining = budget_limit - final_total
        delivery_dates = [
            entry.delivery.estimated_delivery_date
            for entry in items
            if entry.delivery.estimated_delivery_date
        ]
        delivery_date = max(delivery_dates, default=None)
        delivery_status = self._overall_delivery_status(items)

        occasion_score = self._combination_occasion_score(
            items,
            payload,
            occasion_name,
            style_brief,
        )
        colour_score = self._combination_colour_score(items, payload)
        accessory_score = self._accessory_score(combo, payload.accessoryCategories)
        delivery_score = self._delivery_score(items, payload.requiredDate)
        rating_score = self._rating_score(items)
        budget_score = self._budget_score(final_total, budget_limit)
        style_score = self._style_score(items, payload)
        ai_compatibility = ai_score.get("compatibilityScore") if ai_score else None
        breakdown = RecommendationScoreBreakdown(
            occasion=occasion_score,
            colour=colour_score,
            accessories=accessory_score,
            delivery=delivery_score,
            ratings=rating_score,
            budget=budget_score,
            style=style_score,
            occasionMatch=occasion_score,
            colourMatch=colour_score,
            rating=rating_score,
            deliverySuitability=delivery_score,
            budgetUtilisation=budget_score,
            accessoryCompleteness=accessory_score,
            aiCompatibility=ai_compatibility or 0,
        )
        deterministic_score = self._deterministic_score(breakdown, payload)
        final_score = (
            (
                (deterministic_score * Decimal("0.75"))
                + (Decimal(str(ai_compatibility)) * Decimal("0.25"))
            ).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            if ai_compatibility is not None
            else deterministic_score
        )
        explanation = self._deterministic_explanation(
            items,
            payload,
            occasion_name,
            amount_remaining,
            delivery_date,
            delivery_status,
            style_brief,
        )
        styling_tip = self._validated_ai_copy(ai_score, items) or self._deterministic_tip(items)
        response = RecommendationCombination(
            combinationId=combo["id"],
            resultLabel="Alternative Style",
            selectedProducts=[self._serialize_item(entry) for entry in items],
            originalTotal=original_total,
            finalTotal=final_total,
            amountRemaining=amount_remaining,
            deterministicScore=deterministic_score,
            aiCompatibilityScore=ai_compatibility,
            finalScore=final_score,
            scoringMode="ai_enhanced" if ai_compatibility is not None else "rules_based",
            scoreBreakdown=breakdown,
            matchReasons=self._match_reasons(breakdown, combo, amount_remaining, payload),
            matchExplanation=explanation,
            stylingTip=styling_tip,
            overallEstimatedArrival=delivery_date,
            deliveryStatus=delivery_status,
            warnings=combo["warnings"] + self._delivery_warnings(items),
            missingAccessoryCategories=combo["missingAccessoryCategories"],
            usedAiScoring=bool(ai_score),
            relaxationPass=combo.get("relaxationPass", 1),
            relaxationLabel=combo.get("relaxationLabel", RELAXATION_LABELS[1]),
        )
        return {
            "id": combo["id"],
            "response": response,
            "delivery_status_rank": self._status_rank(delivery_status),
            "delivery_date": delivery_date or date.max,
            "rating": breakdown.ratings,
            "colour": breakdown.colour,
            "preference_rank": self._combination_preference_rank(items, payload),
            "remaining": amount_remaining,
            "value": self._value_metric(final_score, rating_score, final_total, budget_limit),
        }

    def _rank_combinations(self, scored: list[dict], payload) -> list[dict]:
        ranked = sorted(
            scored,
            key=lambda combo: (
                combo["preference_rank"],
                self._layer_preference_rank(combo, payload),
                combo["delivery_status_rank"],
                combo["response"].finalScore,
                combo["rating"],
                combo["colour"],
                -int(self._to_paise(combo["remaining"])),
                combo["id"],
            ),
            reverse=True,
        )
        for entry, label in self._label_assignments(ranked):
            entry["response"].resultLabel = label
        return ranked[:MAX_COMBINATIONS]

    def _layer_preference_rank(self, combo: dict, payload) -> int:
        if not self._prefers_layered_outfit(payload):
            return 0
        return int(
            any(
                canonical_category(product.category) in LAYER_CATEGORIES
                for product in combo["response"].selectedProducts
            )
        )

    @staticmethod
    def _prefers_layered_outfit(payload) -> bool:
        occasion_slug = canonical_occasion(
            payload.occasionSlug or payload.occasion or payload.occasionId
        )
        return occasion_slug == "interview"

    @staticmethod
    def _has_layer_item(items: list[CandidateItem]) -> bool:
        return any(
            canonical_category(item.product.get("category")) in LAYER_CATEGORIES for item in items
        )

    def _label_assignments(self, ranked: list[dict]) -> list[tuple[dict, str]]:
        assignments: list[tuple[dict, str]] = []
        claimed_ids: set[str] = set()

        def assign(label: str, candidate: dict | None) -> None:
            if candidate and candidate["id"] not in claimed_ids:
                assignments.append((candidate, label))
                claimed_ids.add(candidate["id"])
                candidate["response"].badges.append(label)

        assign("Best Match", ranked[0] if ranked else None)
        assign(
            "Fastest Delivery",
            min(ranked, key=lambda item: item["delivery_date"], default=None),
        )
        assign("Best Rated", max(ranked, key=lambda item: item["rating"], default=None))
        assign("Best Value", max(ranked, key=lambda item: item["value"], default=None))
        assign("Best Colour Match", max(ranked, key=lambda item: item["colour"], default=None))
        for entry in ranked:
            assign("Alternative Style", entry)
            if len(assignments) >= min(len(ranked), len(RESULT_LABELS)):
                break
        return assignments

    def _deterministic_explanation(
        self,
        items: list[CandidateItem],
        payload,
        occasion_name: str,
        amount_remaining: Decimal,
        delivery_date: date | None,
        delivery_status: DeliveryStatus,
        style_brief: RecommendationStyleBrief,
    ) -> str:
        colours = self._unique_values(entry.variant.get("colour", "") for entry in items)
        matched_colours = [colour for colour in colours if colour in payload.preferredColours]
        accessories = self._unique_values(
            entry.accessory_category for entry in items if entry.accessory_category
        )
        fragments = []
        if matched_colours:
            fragments.append(f"matches your {' and '.join(matched_colours)} preference")
        if payload.accessoryCategories:
            missing = [item for item in payload.accessoryCategories if item not in accessories]
            if not missing:
                fragments.append("includes all requested accessories")
        if style_brief.heroCategories:
            matched_categories = [
                entry.product.get("category")
                for entry in items
                if entry.product.get("category") in style_brief.heroCategories
            ]
            if matched_categories:
                fragments.append(
                    f"leans into {', '.join(self._unique_values(matched_categories)[:2]).lower()}"
                )
        fragments.append(f"remains ₹{int(amount_remaining)} under budget")
        if delivery_date and delivery_status != DeliveryStatus.DELIVERY_UNKNOWN:
            delta_days = (payload.requiredDate - delivery_date).days
            if delta_days > 0:
                fragments.append(f"can arrive {delta_days} days before your required date")
            elif delta_days == 0:
                fragments.append("is scheduled to arrive on your required date")
        sentence = ", ".join(fragments) if fragments else "is a valid catalogue fit"
        return sentence[:1].upper() + sentence[1:] + "."

    def _validated_ai_copy(
        self,
        ai_score: dict | None,
        items: list[CandidateItem],
    ) -> str | None:
        if not ai_score:
            return None
        tip = ai_score.get("stylingTip")
        if not tip:
            return None
        lowered = tip.lower()
        if any(char.isdigit() for char in tip) or "₹" in tip:
            return None
        product_ids = {entry.product["id"].lower() for entry in items}
        if any(product_id in lowered for product_id in product_ids):
            return None
        return tip

    def _deterministic_tip(self, items: list[CandidateItem]) -> str:
        style_tags = self._unique_values(
            tag.lower() for entry in items for tag in entry.product.get("styles", [])
        )
        if "formal" in style_tags or "tailored" in style_tags:
            return "Keep the finishing pieces crisp so the look stays polished."
        if "comfortable" in style_tags or "casual" in style_tags:
            return "Balance the relaxed pieces with one sharper accessory for structure."
        return "Repeat one accent colour across the look for a more cohesive finish."

    def _build_result_summary(
        self,
        best: dict,
        destination_city: str,
        payload,
        occasion_name: str,
        style_brief: RecommendationStyleBrief,
    ) -> str:
        response = best["response"]
        item_count = len(response.selectedProducts)
        return (
            f"{response.resultLabel} for {occasion_name.lower()} styling: {style_brief.aesthetic} "
            f"This edit uses {item_count} catalogue items that stay within budget "
            f"and target delivery to {destination_city}."
        )

    def _no_result_response(
        self,
        payload,
        occasion: dict,
        occasion_name: str,
        reason_code: str,
        stage_counts: dict[str, int],
        suggestions: list[RecommendationSuggestion],
    ) -> dict:
        result = RecommendationResult(
            status="no_results",
            reasonCode=reason_code,
            title=payload.title or f"{occasion_name} Moment",
            summary=self._no_result_message(reason_code, occasion_name),
            theme={
                "gradientStart": occasion["gradientStart"],
                "gradientEnd": occasion["gradientEnd"],
                "accentColour": occasion["accentColour"],
            },
            deliveryAddressId=payload.deliveryAddressId,
            styleBrief=None,
            combinations=[],
            usedFallbackScoring=True,
            rankingWeights=RANKING_WEIGHTS,
            noResultSuggestions=suggestions,
            stageCounts=stage_counts,
            warnings=["Try adjusting one preference to unlock more valid combinations."],
            generatedAt=datetime.now(UTC),
        )
        return {"recommendation": result.model_dump(mode="json")}

    @staticmethod
    def _no_result_message(reason_code: str, occasion_name: str) -> str:
        messages = {
            "NO_OCCASION_PRODUCTS": (
                f"{occasion_name} outfits are being added to the catalogue. "
                "Try Wedding or Interview for complete recommendations right now."
            ),
            "NO_GENDER_PRODUCTS": (
                f"The catalogue has products for {occasion_name}, but none match the gender "
                "selected in your profile."
            ),
            "MISSING_PROFILE_GENDER": (
                "Complete your profile gender to receive personalised recommendations."
            ),
            "NO_SIZE_MATCH": (
                "The catalogue has active products for this moment, but none with your "
                "selected size."
            ),
            "NO_INVENTORY": (
                "The selected size exists in the catalogue, but every matching SKU is "
                "currently out of stock."
            ),
            "NO_DELIVERY_ROUTE": (
                "Matching products exist, but none have a valid stock-and-delivery route "
                "for this address."
            ),
            "BUDGET_TOO_LOW": (
                "Matching stocked products exist, but no complete outfit can stay within "
                "your selected budget."
            ),
            "NO_VALID_TEMPLATE": (
                "The catalogue has candidates, but no valid outfit template could be assembled."
            ),
        }
        return messages.get(reason_code, "No valid catalogue-backed recommendation was found.")

    def _no_result_suggestions(
        self,
        payload,
        candidates: list[CandidateItem],
        matching_products: list[dict],
    ) -> list[RecommendationSuggestion]:
        suggestions: list[RecommendationSuggestion] = []
        catalogue_prices = [
            self._to_decimal(product.get("discountedPrice", 0))
            for product in matching_products
            if product.get("discountedPrice")
        ]
        candidate_prices = [candidate.price for candidate in candidates]
        cheapest = min(candidate_prices or catalogue_prices, default=None)
        budget_limit = payload.resolved_budget
        if cheapest is not None and cheapest > budget_limit:
            increase_by = cheapest - budget_limit
            suggestions.append(
                RecommendationSuggestion(
                    type="budget",
                    action="INCREASE_BUDGET",
                    label=f"Try ₹{int(cheapest)}+",
                    value=int(cheapest),
                    message=(
                        "Increase your budget by at least "
                        f"₹{int(increase_by)} to unlock the cheapest available option."
                    ),
                    evidence=f"Cheapest matching catalogue item is ₹{int(cheapest)}.",
                )
            )
        if payload.accessoryCategories:
            stocked_accessories = {
                candidate.accessory_category
                for candidate in candidates
                if candidate.accessory_category
            }
            missing_accessories = [
                category
                for category in payload.accessoryCategories
                if category not in stocked_accessories
            ]
            accessory_to_remove = (
                missing_accessories[0] if missing_accessories else payload.accessoryCategories[0]
            )
            suggestions.append(
                RecommendationSuggestion(
                    type="accessories",
                    action="REMOVE_ACCESSORY",
                    label=f"Remove {display_category(accessory_to_remove)}",
                    value=accessory_to_remove,
                    message=(
                        "Remove one accessory requirement such as "
                        f"{display_category(accessory_to_remove)} to widen the valid "
                        "combinations."
                    ),
                    evidence=(
                        "Accessories are soft preferences and can be omitted without "
                        "changing the core outfit constraints."
                    ),
                )
            )
        alternative_colour = next(
            (
                candidate.variant.get("colour")
                for candidate in candidates
                if candidate.variant.get("colour") not in payload.avoidedColours
            ),
            None,
        )
        if alternative_colour and alternative_colour not in payload.preferredColours:
            suggestions.append(
                RecommendationSuggestion(
                    type="colour",
                    action="TRY_COLOUR",
                    label=f"Try {alternative_colour}",
                    value=alternative_colour,
                    message=(
                        f"Try {alternative_colour} because it is currently stocked "
                        "in your chosen size."
                    ),
                    evidence="Colour preferences affect ranking, not hard eligibility.",
                )
            )
        available_sizes = [
            variant.get("size")
            for product in matching_products
            for variant in product.get("variants", [])
            if variant.get("isActive", True)
        ]
        alternative_size = next((size for size in available_sizes if size != payload.size), None)
        if alternative_size and alternative_size != payload.size:
            suggestions.append(
                RecommendationSuggestion(
                    type="size",
                    action="TRY_SIZE",
                    label=f"Try {alternative_size}",
                    value=alternative_size,
                    message=f"Select size {alternative_size} to access more stocked variants.",
                    evidence=("Size is a hard constraint, so recommendations never substitute it."),
                )
            )
        suggestions.append(
            RecommendationSuggestion(
                type="date",
                action="CHANGE_DATE",
                label="Choose a later date",
                message="Choose a later required date to allow more delivery routes to qualify.",
                evidence="Late delivery lowers eligibility until the final relaxation pass.",
            )
        )
        return suggestions[:5]

    def _serialize_item(self, item: CandidateItem) -> RecommendationSelectedItem:
        return RecommendationSelectedItem(
            productId=item.product.get("_id") or item.product["id"],
            productName=item.product["name"],
            slug=item.product["slug"],
            brand=item.product["brand"],
            category=item.product["category"],
            subcategory=item.product["subcategory"],
            gender=item.product.get("gender", ""),
            selectedSku=item.variant["sku"],
            size=item.variant["size"],
            colour=item.variant["colour"],
            image=self.product_service._primary_image(item.product),
            discountedPrice=item.price,
            originalPrice=item.original_price,
            averageRating=item.product.get("averageRating", 0),
            ratingCount=item.product.get("ratingCount", 0),
            sourceCity=item.delivery.source_city,
            dispatchHours=item.delivery.dispatch_hours,
            estimatedDeliveryDate=item.delivery.estimated_delivery_date,
            deliveryStatus=item.delivery.delivery_status,
        )

    def _base_deterministic_score(self, combo: dict, payload) -> int:
        items = combo["items"]
        total = sum((entry.price for entry in items), start=ZERO_DECIMAL)
        breakdown = RecommendationScoreBreakdown(
            occasion=self._combination_occasion_score(items, payload, payload.occasion or "", None),
            colour=self._combination_colour_score(items, payload),
            accessories=self._accessory_score(combo, payload.accessoryCategories),
            delivery=self._delivery_score(items, payload.requiredDate),
            ratings=self._rating_score(items),
            budget=self._budget_score(total, payload.resolved_budget),
            style=self._style_score(items, payload),
            occasionMatch=0,
            colourMatch=0,
            rating=0,
            deliverySuitability=0,
            budgetUtilisation=0,
            accessoryCompleteness=0,
        )
        return int(round(self._deterministic_score(breakdown, payload)))

    def _deterministic_score(self, breakdown: RecommendationScoreBreakdown, payload) -> Decimal:
        weighted_components: list[tuple[Decimal, Decimal]] = [
            (Decimal(str(breakdown.occasion)), DETERMINISTIC_WEIGHTS["occasion"]),
            (Decimal(str(breakdown.colour)), DETERMINISTIC_WEIGHTS["colour"]),
            (Decimal(str(breakdown.delivery)), DETERMINISTIC_WEIGHTS["delivery"]),
            (Decimal(str(breakdown.ratings)), DETERMINISTIC_WEIGHTS["ratings"]),
            (Decimal(str(breakdown.budget)), DETERMINISTIC_WEIGHTS["budget"]),
        ]
        if payload.accessoryCategories:
            weighted_components.append(
                (Decimal(str(breakdown.accessories)), DETERMINISTIC_WEIGHTS["accessories"])
            )
        if payload.styleKeywords and breakdown.style is not None:
            weighted_components.append(
                (Decimal(str(breakdown.style)), DETERMINISTIC_WEIGHTS["style"])
            )
        total_weight = sum((weight for _, weight in weighted_components), start=ZERO_DECIMAL)
        score = sum((value * weight for value, weight in weighted_components), start=ZERO_DECIMAL)
        return (score / total_weight).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    def _combination_occasion_score(
        self,
        items: list[CandidateItem],
        payload,
        occasion_name: str,
        style_brief: RecommendationStyleBrief | None,
    ) -> float:
        occasion_slug = canonical_occasion(
            occasion_name or payload.occasionSlug or payload.occasion
        )
        hero_categories = {
            canonical_category(category)
            for category in (style_brief.heroCategories if style_brief else [])
        }
        scores = []
        for item in items:
            tags = {canonical_occasion(tag) for tag in item.product.get("occasions", [])}
            category = canonical_category(item.product.get("category"))
            exact = 26 if occasion_slug in tags else 10
            template = 18 if category in hero_categories else 10
            category_score = (
                20 if self._is_accessory(item.product) or category in CATEGORY_SLUGS else 8
            )
            formality = self._occasion_score(item.product, occasion_name or payload.occasion or "")
            style = self._style_overlap_score(item.product, payload.styleKeywords)
            scores.append(
                min(
                    100,
                    exact + template + category_score + (formality * 0.24) + (style * 0.12),
                )
            )
        return round(sum(scores) / len(scores), 1)

    def _combination_colour_score(self, items: list[CandidateItem], payload) -> float:
        if (
            not payload.preferredColours
            and not payload.colourFamilies
            and not payload.avoidedColours
        ):
            return 70.0
        weighted = []
        for item in items:
            score = self._item_colour_score(item, payload)
            weight = Decimal("1.5") if not item.is_accessory else Decimal("0.7")
            weighted.append((Decimal(str(score)), weight))
        total_weight = sum((weight for _, weight in weighted), start=ZERO_DECIMAL)
        total = sum((score * weight for score, weight in weighted), start=ZERO_DECIMAL)
        return float((total / total_weight).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

    def _item_colour_score(self, item: CandidateItem, payload) -> int:
        colour = item.variant.get("colour")
        family = colour_family(colour, canonical_colour_family(item.variant.get("colourFamily")))
        if colour in payload.avoidedColours:
            return 0
        if self._matches_preferred_colour(item.variant, set(payload.preferredColours)):
            return 100
        if family in payload.colourFamilies:
            return 85
        if harmonises_with_preference(colour, family, payload.preferredColours):
            return 70
        if item.is_accessory and is_neutral_colour(colour, family):
            return 60
        if is_neutral_colour(colour, family):
            return 55
        return 35

    def _colour_preference_rank(self, item: CandidateItem, payload) -> int:
        colour = item.variant.get("colour")
        family = colour_family(colour, canonical_colour_family(item.variant.get("colourFamily")))
        if colour in payload.avoidedColours:
            return -1
        if payload.preferredColours and self._matches_preferred_colour(
            item.variant,
            set(payload.preferredColours),
        ):
            return 4
        if payload.requiredColours and self._matches_preferred_colour(
            item.variant,
            set(payload.requiredColours),
        ):
            return 4
        if payload.colourFamilies and family in payload.colourFamilies:
            return 3
        if payload.preferredColours and harmonises_with_preference(
            colour,
            family,
            payload.preferredColours,
        ):
            return 2
        if is_neutral_colour(colour, family):
            return 1
        return 0

    @staticmethod
    def _matches_preferred_colour(variant: dict, preferred_colours: set[str]) -> bool:
        colour = variant.get("colour")
        if colour in preferred_colours:
            return True
        item_family = colour_family(colour, canonical_colour_family(variant.get("colourFamily")))
        preferred_families = {colour_family(preference) for preference in preferred_colours}
        return bool(item_family and item_family in preferred_families)

    def _rating_score(self, items: list[CandidateItem]) -> float:
        prior_rating = Decimal("4.0")
        prior_reviews = Decimal("8")
        scores = []
        for item in items:
            rating = Decimal(str(item.product.get("averageRating", 0) or prior_rating))
            count = Decimal(str(item.product.get("ratingCount", 0)))
            adjusted = ((rating * count) + (prior_rating * prior_reviews)) / (count + prior_reviews)
            scores.append((adjusted / Decimal("5")) * Decimal("100"))
        return float((sum(scores, start=ZERO_DECIMAL) / len(scores)).quantize(Decimal("0.1")))

    def _style_score(self, items: list[CandidateItem], payload) -> float | None:
        if not payload.styleKeywords:
            return None
        scores = [self._style_overlap_score(item.product, payload.styleKeywords) for item in items]
        return round(sum(scores) / len(scores), 1)

    @staticmethod
    def _style_overlap_score(product: dict, style_keywords: list[str]) -> int:
        if not style_keywords:
            return 70
        product_styles = {style.lower() for style in product.get("styles", [])}
        product_styles.update(tag.lower() for tag in product.get("tags", []))
        matched = len({style.lower() for style in style_keywords}.intersection(product_styles))
        return min(100, 45 + matched * 25)

    @staticmethod
    def _value_metric(
        final_score: Decimal,
        rating_score: float,
        final_total: Decimal,
        budget_limit: Decimal,
    ) -> Decimal:
        price_efficiency = Decimal("100") - ((final_total / budget_limit) * Decimal("35"))
        return (
            (final_score * Decimal("0.55"))
            + (Decimal(str(rating_score)) * Decimal("0.25"))
            + (price_efficiency * Decimal("0.20"))
        )

    @staticmethod
    def _match_reasons(
        breakdown: RecommendationScoreBreakdown,
        combo: dict,
        amount_remaining: Decimal,
        payload,
    ) -> list[str]:
        reasons = []
        if breakdown.occasion >= 80:
            reasons.append("Strong occasion fit from catalogue tags and style cues.")
        if breakdown.colour >= 75:
            reasons.append("Colour mix aligns well with your selected palette.")
        if payload.accessoryCategories and breakdown.accessories == 100:
            reasons.append("Includes every requested accessory category.")
        if breakdown.delivery >= 80:
            reasons.append("Delivery timing has a comfortable buffer.")
        if breakdown.ratings >= 78:
            reasons.append("Uses products with reliable review confidence.")
        if breakdown.budget >= 85:
            reasons.append(f"Uses the budget sensibly with ₹{int(amount_remaining)} remaining.")
        if combo.get("missingAccessoryCategories"):
            reasons.append("Some optional accessories were omitted to keep the outfit valid.")
        return reasons[:3] or ["Valid catalogue-backed match for your selections."]

    def _colour_score(self, variant: dict, payload) -> int:
        score = 55
        colour = variant.get("colour")
        family = canonical_colour_family(variant.get("colourFamily"))
        if self._matches_preferred_colour(variant, set(payload.preferredColours)):
            score += 25
        if self._matches_preferred_colour(variant, set(payload.requiredColours)):
            score += 30
        if family in payload.colourFamilies:
            score += 12
        if colour in payload.avoidedColours:
            score -= 40
        return max(0, min(score, 100))

    def _combination_preference_rank(self, items: list[CandidateItem], payload) -> int:
        preferred_colours = set(payload.preferredColours)
        if not preferred_colours:
            return 0
        main_matches = sum(
            1
            for item in items
            if not item.is_accessory
            and self._matches_preferred_colour(item.variant, preferred_colours)
        )
        accessory_matches = sum(
            1
            for item in items
            if item.is_accessory and self._matches_preferred_colour(item.variant, preferred_colours)
        )
        if main_matches:
            return 10 + accessory_matches
        return accessory_matches

    def _occasion_score(self, item: dict, occasion: str) -> int:
        formality = FORMALITY_SCORE.get(item.get("formalityLevel", "").lower(), 60)
        target = FORMALITY_SCORE.get(OCCASION_FORMALITY.get(occasion, "medium"), 60)
        return max(0, 100 - abs(formality - target))

    async def _count_products(self, *, active_only: bool) -> int:
        collection = getattr(self.product_repository, "collection", None)
        if hasattr(collection, "count_documents"):
            query = {"isActive": True} if active_only else {}
            return await collection.count_documents(query)
        return len(await self.product_repository.list_all(active_only=active_only))

    @staticmethod
    def _development_seed_fallback_enabled() -> bool:
        return os.environ.get("APP_ENV", "development").lower() != "production"

    @staticmethod
    def _load_seed_file(name: str) -> list[dict]:
        try:
            return json.loads((SEED_DIR / name).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Unable to load development seed file %s: %s", name, exc)
            return []

    def _load_seed_products(self) -> list[dict]:
        products = [
            product
            for product in self._load_seed_file("products.json")
            if product.get("isActive", True)
        ]
        for product in products:
            product.setdefault("_id", product.get("id"))
        logger.info("Using development seed catalogue fallback because MongoDB products are empty.")
        return products

    def _load_seed_inventory_map(self, sku_list: list[str]) -> dict[str, list[dict]]:
        sku_set = set(sku_list)
        inventory_map: dict[str, list[dict]] = {}
        for record in self._load_seed_file("inventory.json"):
            if record.get("sku") in sku_set:
                inventory_map.setdefault(record["sku"], []).append(record)
        return inventory_map

    def _count_size_matched_variants(self, products: list[dict], size: str) -> int:
        return sum(
            1
            for product in products
            for variant in product.get("variants", [])
            if variant.get("isActive", True) and self._variant_matches_size(product, variant, size)
        )

    def _count_stock_matched_variants(
        self,
        products: list[dict],
        inventory_map: dict[str, list[dict]],
        size: str,
    ) -> int:
        return sum(
            1
            for product in products
            for variant in product.get("variants", [])
            if variant.get("isActive", True)
            and self._variant_matches_size(product, variant, size)
            and any(
                record.get("quantity", 0) > 0 for record in inventory_map.get(variant["sku"], [])
            )
        )

    def _reason_for_no_clothing(self, stage_counts: dict[str, int]) -> str:
        if stage_counts["sizeMatchedVariants"] == 0:
            return "NO_SIZE_MATCH"
        if stage_counts["stockMatchedVariants"] == 0:
            return "NO_INVENTORY"
        return "NO_DELIVERY_ROUTE"


    @staticmethod
    def _catalogue_gender_for_user(gender: str | None) -> str | None:
        normalized = (gender or "").strip().lower()
        if normalized in {"woman", "women"}:
            return "Women"
        if normalized in {"man", "men"}:
            return "Men"
        return None

    @classmethod
    def _product_matches_profile_gender(cls, product: dict, profile_gender: str | None) -> bool:
        if not profile_gender:
            return True
        return (product.get("gender") or "").strip().lower() == profile_gender.lower()

    def _product_matches_occasion(self, product: dict, occasion_slug: str) -> bool:
        normalized_slug = canonical_occasion(occasion_slug)
        occasion_slugs = {
            canonical_occasion(occasion) for occasion in product.get("occasionSlugs", [])
        }
        occasion_names = {canonical_occasion(occasion) for occasion in product.get("occasions", [])}
        return normalized_slug in occasion_slugs or normalized_slug in occasion_names

    def _is_valid_product(self, product: dict) -> bool:
        return bool(
            product.get("id")
            and product.get("slug")
            and product.get("variants")
            and canonical_category(product.get("category")) in CATEGORY_SLUGS
        )

    def _log_diagnostics(
        self,
        payload,
        occasion_slug: str,
        stage_counts: dict[str, int],
        destination_city: str,
    ) -> None:
        if os.environ.get("APP_ENV", "development").lower() == "production":
            return
        if not logger.isEnabledFor(logging.INFO):
            return
        logger.info(
            "recommendation diagnostics occasion=%s size=%s destination=%s counts=%s",
            occasion_slug,
            payload.size,
            destination_city,
            stage_counts,
        )

    @staticmethod
    def _is_neutral_or_harmonising(variant: dict) -> bool:
        colour = (variant.get("colour") or "").lower()
        family = canonical_colour_family(variant.get("colourFamily"))
        return colour in {"black", "white", "ivory", "beige", "navy", "grey"} or family in {
            "neutrals",
            "black",
            "white",
            "blue",
            "metallic",
        }

    @staticmethod
    def _variant_matches_size(product: dict, variant: dict, size: str) -> bool:
        variant_size = str(variant.get("size") or "").upper()
        if RecommendationService._is_accessory(product):
            return variant_size == "ONE_SIZE" or bool(variant_size)
        if canonical_category(product.get("category")) == "saree":
            return variant_size == "FREE"
        return variant_size == str(size).upper()

    @staticmethod
    def _resolve_destination_address(user: dict, delivery_address_id: str) -> dict | None:
        addresses = user.get("addresses", [])
        requested = next(
            (address for address in addresses if address.get("id") == delivery_address_id),
            None,
        )
        if requested:
            return requested

        default_address_id = user.get("defaultAddressId")
        default_address = next(
            (address for address in addresses if address.get("id") == default_address_id),
            None,
        )
        return default_address or (addresses[0] if addresses else None)

    async def _create_style_brief(
        self,
        payload: AIMomentBriefRequest,
    ) -> RecommendationStyleBrief:
        if hasattr(self.ai_service, "compose_moment_brief"):
            style_brief_raw = await self.ai_service.compose_moment_brief(payload)
            return RecommendationStyleBrief(
                provider=style_brief_raw["provider"],
                usedFallback=style_brief_raw["usedFallback"],
                **style_brief_raw["brief"],
            )

        palette_note = ", ".join(
            payload.preferredColours or payload.colourFamilies or ["balanced tones"]
        )
        return RecommendationStyleBrief(
            provider="compatibility-fallback",
            usedFallback=True,
            headline=f"{payload.occasion} moment brief",
            aesthetic=(
                f"A {', '.join(payload.styleKeywords or ['polished'])} edit for "
                f"{payload.occasion.lower()} plans."
            ),
            paletteNote=f"Lean into {palette_note} where possible.",
            styleKeywords=payload.styleKeywords,
            materialKeywords=[],
            searchTags=[payload.occasion.lower()],
            accessoryPriorities=payload.accessoryCategories,
            heroCategories=[],
            avoidNotes=[f"Avoid {colour.lower()}." for colour in payload.avoidedColours[:3]],
        )

    def _brief_alignment_score(
        self,
        item: dict,
        variant: dict,
        payload,
        style_brief: RecommendationStyleBrief,
    ) -> int:
        score = 48
        category = canonical_category(item.get("category", ""))
        tags = {tag.lower() for tag in item.get("tags", [])}
        tags.update(style.lower() for style in item.get("styles", []))
        tags.update(material.lower() for material in item.get("materials", []))
        tags.add(item.get("subcategory", "").lower())
        tags.add(category)
        variant_colour = (variant.get("colour") or "").lower()
        colour_family = (variant.get("colourFamily") or "").lower()

        hero_categories = {canonical_category(category) for category in style_brief.heroCategories}
        if category in hero_categories:
            score += 18
        if any(keyword.lower() in tags for keyword in style_brief.styleKeywords):
            score += 12
        if any(keyword.lower() in tags for keyword in style_brief.materialKeywords):
            score += 10
        if any(tag.lower() in tags for tag in style_brief.searchTags):
            score += 10
        if variant_colour in {colour.lower() for colour in payload.preferredColours}:
            score += 8
        if colour_family in {family.lower() for family in payload.colourFamilies}:
            score += 6
        if variant_colour in {colour.lower() for colour in payload.avoidedColours}:
            score -= 25
        if self._is_accessory(item):
            accessory_category = self._accessory_category(item)
            if accessory_category in style_brief.accessoryPriorities:
                score += 12
        return max(0, min(score, 100))

    def _delivery_score(self, items: list[CandidateItem], required_date: date) -> int:
        delivery_dates = [
            entry.delivery.estimated_delivery_date
            for entry in items
            if entry.delivery.estimated_delivery_date
        ]
        if len(delivery_dates) != len(items):
            return 0
        latest_arrival = max(delivery_dates)
        buffer_days = (required_date - latest_arrival).days
        if buffer_days >= 3:
            return 100
        if buffer_days == 2:
            return 90
        if buffer_days == 1:
            return 80
        if buffer_days == 0:
            return 65
        if buffer_days == -1:
            return 30
        return 10

    def _budget_score(self, total: Decimal, budget: Decimal) -> int:
        if budget <= ZERO_DECIMAL:
            return 0
        ratio = total / budget
        if Decimal("0.65") <= ratio <= Decimal("0.90"):
            return 100
        if Decimal("0.50") <= ratio < Decimal("0.65"):
            return 85
        if Decimal("0.90") < ratio <= Decimal("1.00"):
            return 80
        if Decimal("0.35") <= ratio < Decimal("0.50"):
            return 65
        return 50

    def _accessory_score(self, combo: dict, requested_categories: list[str]) -> int:
        if not requested_categories:
            return 0
        matched = len(requested_categories) - len(combo["missingAccessoryCategories"])
        return round((matched / len(requested_categories)) * 100)

    @staticmethod
    def _normalize_occasion_token(value: str | None) -> str:
        if not value:
            return ""
        return value.strip().lower().replace("_", "-").replace(" ", "-")

    async def _resolve_occasion(self, payload) -> dict:
        async def try_lookup(token: str | None) -> dict | None:
            normalized = self._normalize_occasion_token(token)
            if not normalized:
                return None

            base_token = normalized.removeprefix("occasion-")
            candidates = [normalized, base_token, f"occasion-{base_token}"]
            for candidate in dict.fromkeys(candidates):
                occasion = await self.occasion_repository.get_by_id(candidate)
                if occasion:
                    return occasion
                occasion = await self.occasion_repository.get_by_slug(candidate)
                if occasion:
                    return occasion

            for occasion in await self.occasion_repository.list_active():
                if (
                    self._normalize_occasion_token(occasion.get("name")) == normalized
                    or self._normalize_occasion_token(occasion.get("slug")) == normalized
                    or self._normalize_occasion_token(occasion.get("id") or occasion.get("_id"))
                    == normalized
                ):
                    return occasion
            return None

        occasion = None
        if payload.occasionId:
            occasion = await try_lookup(payload.occasionId)
        if not occasion and payload.occasionSlug:
            occasion = await try_lookup(payload.occasionSlug)
        if not occasion and payload.occasion:
            occasion = await try_lookup(payload.occasion)
        if not occasion:
            fallback_tokens = [payload.occasionSlug, payload.occasion, payload.occasionId]
            for token in fallback_tokens:
                base_token = self._normalize_occasion_token(token).removeprefix("occasion-")
                if base_token in DEFAULT_OCCASION_THEMES:
                    return DEFAULT_OCCASION_THEMES[base_token]
        if not occasion:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Occasion not found.")
        return occasion

    def _overall_delivery_status(self, items: list[CandidateItem]) -> DeliveryStatus:
        statuses = [entry.delivery.delivery_status for entry in items]
        if all(status == DeliveryStatus.ARRIVES_ON_TIME for status in statuses):
            return DeliveryStatus.ARRIVES_ON_TIME
        if DeliveryStatus.CANNOT_ARRIVE_ON_TIME in statuses:
            return DeliveryStatus.CANNOT_ARRIVE_ON_TIME
        if DeliveryStatus.DELIVERY_UNKNOWN in statuses:
            return DeliveryStatus.DELIVERY_UNKNOWN
        return DeliveryStatus.DELIVERY_RISK

    def _delivery_warnings(self, items: list[CandidateItem]) -> list[str]:
        warnings = [entry.delivery.warning for entry in items if entry.delivery.warning]
        return self._unique_values(warnings)

    def _collect_global_warnings(self, ranked: list[dict]) -> list[str]:
        return self._unique_values(
            warning for combo in ranked for warning in combo["response"].warnings
        )

    @staticmethod
    def _status_rank(status: DeliveryStatus) -> int:
        return {
            DeliveryStatus.ARRIVES_ON_TIME: 4,
            DeliveryStatus.DELIVERY_RISK: 3,
            DeliveryStatus.DELIVERY_UNKNOWN: 2,
            DeliveryStatus.CANNOT_ARRIVE_ON_TIME: 1,
        }[status]

    @staticmethod
    def _to_decimal(value) -> Decimal:
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def _to_paise(value: Decimal) -> int:
        scaled = value * PAISE_MULTIPLIER
        return int(scaled.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    @staticmethod
    def _unique_values(values) -> list:
        seen = []
        for value in values:
            if value and value not in seen:
                seen.append(value)
        return seen

    @staticmethod
    def _is_accessory(item: dict) -> bool:
        return RecommendationService._accessory_category(item) is not None

    @staticmethod
    def _accessory_category(item: dict) -> str | None:
        bucket = f"{item.get('category', '')} {item.get('subcategory', '')}".lower()
        for label, keywords in ACCESSORY_KEYWORD_MAP.items():
            if any(keyword in bucket for keyword in keywords):
                return label
        return None
