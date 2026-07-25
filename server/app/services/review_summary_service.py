from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status

from app.schemas.review import ReviewSummaryEnvelope, ReviewSummaryPublic


class ReviewSummaryService:
    def __init__(
        self,
        review_repository,
        review_summary_repository,
        product_repository,
        ai_service,
    ):
        self.review_repository = review_repository
        self.review_summary_repository = review_summary_repository
        self.product_repository = product_repository
        self.ai_service = ai_service

    async def get_summary(self, product_id: str) -> dict:
        product = await self.product_repository.get_by_id(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

        reviews = await self.review_repository.list_all_by_product(product_id)
        if len(reviews) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least two reviews are required before a summary can be generated.",
            )

        latest_timestamp = max(review["updatedAt"] for review in reviews)
        cache = await self.review_summary_repository.get_cache(product_id)
        if (
            cache
            and cache.get("reviewCount") == len(reviews)
            and cache.get("latestReviewTimestamp") == latest_timestamp
        ):
            return {"summary": cache["payload"]}

        summary = await self.ai_service.summarize_reviews(reviews)
        payload = ReviewSummaryPublic(
            overallSentiment=summary["overallSentiment"],
            mostCommonPositives=summary["mostCommonPositives"],
            mostCommonComplaints=summary["mostCommonComplaints"],
            fitSummary=summary["fitSummary"],
            qualitySummary=summary["qualitySummary"],
            colourAccuracySummary=summary["colourAccuracySummary"],
            reviewCount=len(reviews),
            generatedAt=datetime.now(UTC),
            usedFallback=summary["usedFallback"],
        ).model_dump(mode="json")
        await self.review_summary_repository.upsert_cache(
            product_id,
            latest_review_timestamp=latest_timestamp,
            review_count=len(reviews),
            payload=payload,
        )
        return ReviewSummaryEnvelope(summary=ReviewSummaryPublic(**payload)).model_dump(mode="json")
