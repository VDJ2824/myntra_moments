from fastapi import HTTPException, status

from app.schemas.review import ReviewListEnvelope, ReviewPublic, ReviewUpdate


class ReviewService:
    def __init__(self, review_repository, product_repository, review_summary_repository):
        self.review_repository = review_repository
        self.product_repository = product_repository
        self.review_summary_repository = review_summary_repository

    @staticmethod
    def _serialize_review(review: dict) -> dict:
        payload = {**review, "id": review["_id"]}
        payload.pop("_id", None)
        return ReviewPublic(**payload).model_dump(mode="json")

    async def list_reviews(self, product_id: str, page: int = 1, page_size: int = 10) -> dict:
        product = await self.product_repository.get_by_id(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        reviews, total = await self.review_repository.list_by_product(product_id, page, page_size)
        return ReviewListEnvelope(
            reviews=[ReviewPublic(**{**review, "id": review["_id"]}) for review in reviews],
            meta={
                "page": page,
                "pageSize": page_size,
                "total": total,
                "totalPages": max((total + page_size - 1) // page_size, 1),
            },
        ).model_dump(mode="json")

    async def create_review(self, product_id: str, current_user: dict, payload) -> dict:
        product = await self.product_repository.get_by_id(product_id)
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
        existing_review = await self.review_repository.find_by_product_and_user(
            product_id, current_user["id"]
        )
        if existing_review:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already reviewed this product.",
            )
        created_review = await self.review_repository.create(
            {
                **payload.model_dump(),
                "productId": product_id,
                "userId": current_user["id"],
            }
        )
        await self._sync_rating_summary(product_id)
        await self.review_summary_repository.delete_cache(product_id)
        return self._serialize_review(created_review)

    async def update_review(
        self, review_id: str, current_user: dict, payload: ReviewUpdate
    ) -> dict:
        review = await self.review_repository.find_by_id(review_id)
        if not review:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
        if review["userId"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You cannot modify this review."
            )
        updated_review = await self.review_repository.update(
            review_id,
            payload.model_dump(exclude_none=True),
        )
        await self._sync_rating_summary(review["productId"])
        await self.review_summary_repository.delete_cache(review["productId"])
        return self._serialize_review(updated_review)

    async def delete_review(self, review_id: str, current_user: dict) -> None:
        review = await self.review_repository.find_by_id(review_id)
        if not review:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
        if review["userId"] != current_user["id"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You cannot delete this review."
            )
        await self.review_repository.delete(review_id)
        await self._sync_rating_summary(review["productId"])
        await self.review_summary_repository.delete_cache(review["productId"])

    async def _sync_rating_summary(self, product_id: str) -> None:
        average_rating, rating_count = await self.review_repository.calculate_rating_summary(
            product_id
        )
        await self.product_repository.update_rating_summary(
            product_id, average_rating, rating_count
        )
