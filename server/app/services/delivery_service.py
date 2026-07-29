from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from app.core.dates import current_ist_date
from app.schemas.recommendation import DeliveryStatus

ROOT_DIR = Path(__file__).resolve().parents[3]
SEED_DIR = ROOT_DIR / "seed"
SERVICE_REGION_BY_CITY = {
    "Meerut": "Delhi",
    "Ghaziabad": "Delhi",
    "Noida": "Delhi",
    "Gurugram": "Delhi",
}


@dataclass
class DeliveryOption:
    source_city: str | None
    dispatch_hours: int | None
    estimated_delivery_date: date | None
    delivery_status: DeliveryStatus
    shipping_cost: int
    warning: str | None = None


class DeliveryService:
    def __init__(self, delivery_rule_repository):
        self.delivery_rule_repository = delivery_rule_repository

    async def choose_delivery_option(
        self,
        inventory_records: list[dict],
        destination_city: str,
        required_date: date,
    ) -> DeliveryOption:
        service_destination_city = SERVICE_REGION_BY_CITY.get(destination_city, destination_city)
        available_records = [
            record for record in inventory_records if record.get("quantity", 0) > 0
        ]
        if not available_records:
            return DeliveryOption(
                source_city=None,
                dispatch_hours=None,
                estimated_delivery_date=None,
                delivery_status=DeliveryStatus.DELIVERY_UNKNOWN,
                shipping_cost=0,
                warning="No stock is currently available for this SKU.",
            )

        same_city = [
            record for record in available_records if record.get("city") == service_destination_city
        ]
        ordered_records = same_city + [
            record for record in available_records if record.get("city") != service_destination_city
        ]

        best_option: DeliveryOption | None = None
        for record in ordered_records:
            source_city = record.get("city")
            if not source_city:
                continue

            rule = await self.delivery_rule_repository.get_rule(
                source_city, service_destination_city
            )
            if not rule:
                rule = self._development_seed_rule(source_city, service_destination_city)
            if not rule:
                option = DeliveryOption(
                    source_city=source_city,
                    dispatch_hours=record.get("dispatchHours"),
                    estimated_delivery_date=None,
                    delivery_status=DeliveryStatus.DELIVERY_UNKNOWN,
                    shipping_cost=0,
                    warning=(
                        f"No delivery rule exists from {source_city} to {service_destination_city}."
                    ),
                )
            else:
                dispatch_hours = int(record.get("dispatchHours", 24))
                dispatch_days = dispatch_hours / 24
                estimated_days = int(rule.get("estimatedDays", 0))
                total_days = dispatch_days + estimated_days
                arrival = current_ist_date() + timedelta(days=int(total_days))
                option = DeliveryOption(
                    source_city=source_city,
                    dispatch_hours=dispatch_hours,
                    estimated_delivery_date=arrival,
                    delivery_status=self._status_for(arrival, required_date),
                    shipping_cost=int(round(float(rule.get("shippingCost", 0)) * 100)),
                )

            if self._is_better_option(option, best_option, service_destination_city):
                best_option = option

        return best_option or DeliveryOption(
            source_city=None,
            dispatch_hours=None,
            estimated_delivery_date=None,
            delivery_status=DeliveryStatus.DELIVERY_UNKNOWN,
            shipping_cost=0,
            warning="No delivery route could be determined.",
        )

    @staticmethod
    def _status_for(arrival: date, required_date: date) -> DeliveryStatus:
        if arrival <= required_date - timedelta(days=1):
            return DeliveryStatus.ARRIVES_ON_TIME
        if arrival == required_date:
            return DeliveryStatus.DELIVERY_RISK
        return DeliveryStatus.CANNOT_ARRIVE_ON_TIME

    @staticmethod
    def _rank_status(status: DeliveryStatus) -> int:
        return {
            DeliveryStatus.ARRIVES_ON_TIME: 4,
            DeliveryStatus.DELIVERY_RISK: 3,
            DeliveryStatus.DELIVERY_UNKNOWN: 2,
            DeliveryStatus.CANNOT_ARRIVE_ON_TIME: 1,
        }[status]

    def _is_better_option(
        self,
        candidate: DeliveryOption,
        current: DeliveryOption | None,
        destination_city: str,
    ) -> bool:
        if current is None:
            return True

        candidate_same_city = candidate.source_city == destination_city
        current_same_city = current.source_city == destination_city
        if candidate_same_city != current_same_city:
            return candidate_same_city

        candidate_rank = self._rank_status(candidate.delivery_status)
        current_rank = self._rank_status(current.delivery_status)
        if candidate_rank != current_rank:
            return candidate_rank > current_rank

        candidate_date = candidate.estimated_delivery_date or date.max
        current_date = current.estimated_delivery_date or date.max
        if candidate_date != current_date:
            return candidate_date < current_date

        return (candidate.dispatch_hours or 10**9) < (current.dispatch_hours or 10**9)

    @staticmethod
    def _development_seed_rule(source_city: str, destination_city: str) -> dict | None:
        if os.environ.get("APP_ENV", "development").lower() == "production":
            return None

        try:
            rules = json.loads((SEED_DIR / "delivery-rules.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

        for rule in rules:
            if (
                rule.get("sourceCity") == source_city
                and rule.get("destinationCity") == destination_city
                and rule.get("isActive", True)
            ):
                return rule
        return None
