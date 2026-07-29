from __future__ import annotations

from datetime import UTC, date, datetime, timezone
from uuid import uuid4

from fastapi.encoders import jsonable_encoder


class MomentRepository:
    def __init__(self, database):
        self.collection = database.moments

    async def list_by_user(self, user_id: str) -> list[dict]:
        cursor = self.collection.find({"userId": user_id})
        items = [item async for item in cursor]
        return sorted(items, key=self._sort_key)

    async def find_by_id_for_user(self, moment_id: str, user_id: str) -> dict | None:
        return await self.collection.find_one({"_id": moment_id, "userId": user_id})

    async def create(self, document: dict) -> dict:
        stored = jsonable_encoder(
            {
                **document,
                "_id": document.get("id") or str(uuid4()),
                "status": document.get("status", "active"),
                "pausedAt": document.get("pausedAt"),
                "reactivatedAt": document.get("reactivatedAt"),
                "createdAt": document.get("createdAt", datetime.now(UTC)),
                "updatedAt": document.get("updatedAt", datetime.now(UTC)),
            },
            custom_encoder={datetime: lambda value: value},
        )
        await self.collection.insert_one(stored)
        return stored

    async def update_name(self, moment_id: str, user_id: str, name: str) -> dict | None:
        await self.collection.update_one(
            {"_id": moment_id, "userId": user_id},
            {"$set": {"name": name, "updatedAt": datetime.now(UTC)}},
        )
        return await self.find_by_id_for_user(moment_id, user_id)

    async def delete(self, moment_id: str, user_id: str) -> None:
        await self.collection.delete_one({"_id": moment_id, "userId": user_id})

    async def update_status(self, moment_id: str, user_id: str, status_value: str) -> dict | None:
        now = datetime.now(UTC)
        update = {
            "status": status_value,
            "updatedAt": now,
            "pausedAt": now if status_value == "paused" else None,
            "reactivatedAt": now if status_value == "active" else None,
        }
        await self.collection.update_one(
            {"_id": moment_id, "userId": user_id},
            {"$set": update},
        )
        return await self.find_by_id_for_user(moment_id, user_id)

    async def update_combination(
        self,
        moment_id: str,
        user_id: str,
        *,
        selected_combination: dict,
        product_ids: list[str],
        selected_skus: list[str],
    ) -> dict | None:
        await self.collection.update_one(
            {"_id": moment_id, "userId": user_id},
            {
                "$set": {
                    "selectedCombination": jsonable_encoder(
                        selected_combination,
                        custom_encoder={datetime: lambda value: value},
                    ),
                    "productIds": product_ids,
                    "selectedSkus": selected_skus,
                    "updatedAt": datetime.now(UTC),
                }
            },
        )
        return await self.find_by_id_for_user(moment_id, user_id)

    async def latest_for_user(self, user_id: str) -> dict | None:
        items = await self.list_by_user(user_id)
        active_items = [item for item in items if item.get("status", "active") == "active"]
        items = active_items or items
        return items[0] if items else None

    @staticmethod
    def _sort_key(moment: dict) -> tuple:
        status = moment.get("status", "active")
        required_date = MomentRepository._required_date_sort_value(moment.get("requiredDate"))
        updated_at = MomentRepository._stable_timestamp(
            moment.get("updatedAt"),
            moment.get("savedAt"),
            moment.get("createdAt"),
        )
        paused_at = MomentRepository._stable_timestamp(
            moment.get("pausedAt"),
            moment.get("updatedAt"),
            moment.get("savedAt"),
            moment.get("reactivatedAt"),
            moment.get("createdAt"),
        )
        if status == "paused":
            return (1, -paused_at, -updated_at)
        return (
            0,
            required_date,
            -updated_at,
        )

    @staticmethod
    def _stable_timestamp(*values) -> float:
        for value in values:
            timestamp = MomentRepository._datetime_timestamp(value)
            if timestamp:
                return timestamp
        return 0.0

    @staticmethod
    def _datetime_timestamp(value) -> float:
        parsed = MomentRepository._coerce_datetime(value)
        return parsed.timestamp() if parsed else 0.0

    @staticmethod
    def _coerce_datetime(value) -> datetime | None:
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, date):
            parsed = datetime.combine(value, datetime.min.time())
        elif isinstance(value, str):
            normalized = value.strip()
            if not normalized:
                return None
            if normalized.endswith("Z"):
                normalized = f"{normalized[:-1]}+00:00"
            try:
                parsed = datetime.fromisoformat(normalized)
            except ValueError:
                try:
                    parsed = datetime.combine(date.fromisoformat(normalized), datetime.min.time())
                except ValueError:
                    return None
        else:
            return None

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    @staticmethod
    def _required_date_sort_value(value) -> tuple[int, int]:
        parsed = MomentRepository._coerce_date(value)
        if parsed is None:
            return (1, date.max.toordinal())
        return (0, parsed.toordinal())

    @staticmethod
    def _coerce_date(value) -> date | None:
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            normalized = value.strip()
            if not normalized:
                return None
            if normalized.endswith("Z"):
                normalized = f"{normalized[:-1]}+00:00"
            try:
                return datetime.fromisoformat(normalized).date()
            except ValueError:
                try:
                    return date.fromisoformat(normalized)
                except ValueError:
                    return None
        return None
