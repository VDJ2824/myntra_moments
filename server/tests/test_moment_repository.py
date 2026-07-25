from __future__ import annotations

from datetime import date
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


class FakeDatabase:
    def __init__(self):
        self.moments = EncodingCollection()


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
