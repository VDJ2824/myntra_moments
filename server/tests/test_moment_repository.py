from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from bson import BSON

from app.repositories.moment_repository import MomentRepository


class EncodingCollection:
    def __init__(self):
        self.stored = None

    async def insert_one(self, document):
        BSON.encode(document)
        self.stored = document


class SortingCursor:
    def __init__(self, items):
        self.items = list(items)
        self.index = 0

    def __aiter__(self):
        self.index = 0
        return self

    async def __anext__(self):
        if self.index >= len(self.items):
            raise StopAsyncIteration
        item = self.items[self.index]
        self.index += 1
        return item


class SortingCollection(EncodingCollection):
    def __init__(self, items):
        super().__init__()
        self.items = list(items)

    def find(self, query):
        return SortingCursor(item for item in self.items if item.get("userId") == query["userId"])


class FakeDatabase:
    def __init__(self, collection=None):
        self.moments = collection or EncodingCollection()


@pytest.mark.asyncio
async def test_moment_repository_encodes_recommendation_snapshot_for_mongodb():
    database = FakeDatabase()
    repository = MomentRepository(database)

    stored = await repository.create(
        {
            "userId": "user-001",
            "name": "Wedding Moment",
            "occasion": "Wedding",
            "requiredDate": date(2026, 7, 29),
            "budget": Decimal("10000"),
            "selectedCombination": {
                "combinationId": "combo-1",
                "totalPriceAtSelection": Decimal("4499.00"),
                "deliveryEstimateSnapshot": {"overallEstimatedArrival": date(2026, 7, 26)},
            },
        }
    )

    assert database.moments.stored == stored
    assert stored["budget"] == 10000
    assert stored["requiredDate"] == "2026-07-29"
    assert stored["selectedCombination"]["totalPriceAtSelection"] == 4499.0
    assert isinstance(stored["createdAt"], datetime)
    assert isinstance(stored["updatedAt"], datetime)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (datetime(2026, 7, 29, 8, 30, tzinfo=UTC), True),
        ("2026-07-29T08:30:00Z", True),
        ("2026-07-29T08:30:00+00:00", True),
        ("2026-07-29T08:30:00", True),
        (None, False),
        ("not-a-date", False),
    ],
)
def test_datetime_timestamp_handles_legacy_values(value, expected):
    timestamp = MomentRepository._datetime_timestamp(value)
    assert (timestamp > 0) is expected


def test_sort_key_orders_active_before_paused_with_mixed_legacy_dates():
    older_active = {
        "_id": "moment-older",
        "userId": "user-001",
        "status": "active",
        "requiredDate": "2026-08-10",
        "updatedAt": "2026-07-29T08:00:00Z",
    }
    nearer_active = {
        "_id": "moment-nearer",
        "userId": "user-001",
        "status": "active",
        "requiredDate": date(2026, 8, 2),
        "updatedAt": datetime(2026, 7, 29, 9, 0, tzinfo=UTC),
    }
    paused = {
        "_id": "moment-paused",
        "userId": "user-001",
        "status": "paused",
        "requiredDate": "2026-08-01",
        "updatedAt": "2026-07-29T10:00:00Z",
        "pausedAt": "2026-07-29T10:15:00Z",
    }

    ordered = sorted([paused, older_active, nearer_active], key=MomentRepository._sort_key)
    assert [moment["_id"] for moment in ordered] == [
        "moment-nearer",
        "moment-older",
        "moment-paused",
    ]


@pytest.mark.asyncio
async def test_latest_for_user_handles_mixed_datetime_and_string_records():
    collection = SortingCollection(
        [
            {
                "_id": "paused-latest",
                "userId": "user-001",
                "status": "paused",
                "requiredDate": "2026-08-05",
                "updatedAt": "2026-07-29T11:00:00Z",
                "pausedAt": "2026-07-29T11:05:00Z",
            },
            {
                "_id": "active-nearest",
                "userId": "user-001",
                "status": "active",
                "requiredDate": "2026-08-01",
                "updatedAt": datetime(2026, 7, 29, 10, 0, tzinfo=UTC),
            },
            {
                "_id": "active-malformed",
                "userId": "user-001",
                "status": "active",
                "requiredDate": "bad-date",
                "updatedAt": "not-a-date",
                "createdAt": "2026-07-28T10:00:00Z",
            },
        ]
    )
    repository = MomentRepository(FakeDatabase(collection))

    latest = await repository.latest_for_user("user-001")

    assert latest["_id"] == "active-nearest"
