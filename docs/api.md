# Myntra Moments API

## Base URL

- Development: `http://localhost:8000/api`

## Response Shape

Successful responses:

```json
{
  "success": true,
  "message": "Human-readable status",
  "data": {}
}
```

Error responses:

```json
{
  "success": false,
  "message": "Human-readable error",
  "errors": {}
}
```

## Health

### `GET /health`

Returns service availability.

## Authentication

### `POST /auth/register`

Creates a user, hashes the password, stores the account, and sets an httpOnly session cookie.

### `POST /auth/login`

Still available on the backend for completeness. The current frontend phase intentionally remains registration-first.

### `GET /auth/me`

Restores the current user session from the cookie.

### `POST /auth/logout`

Clears the auth cookie.

## Homepage

### `GET /homepage`

Returns the authenticated homepage payload:

- backend-managed carousel slides
- active occasions
- featured products
- a featured saved Moment when the current user has one

## Moment Builder AI

### `POST /ai/extract-preferences`

Accepts optional natural-language moment text and returns a strict, typed extraction envelope with supported occasion, budget, colour, accessory, size, and date suggestions plus confidences, ambiguities, and missing details.

Behavior:

- graceful fallback when AI is disabled or unavailable
- rejects invalid provider JSON with a gateway error
- never auto-submits the wizard
- filters unsupported values before returning them to the client

## Recommendations

### `POST /recommendations/generate`

Generates a typed moment recommendation from the protected five-step builder payload.

Behavior:

- validates the authenticated user and selected delivery address
- normalizes display values such as `Wedding`, `Date Night`, `Footwear`, and `Jewellery` to canonical catalogue slugs internally
- applies hard constraints for active products, clothing size, positive inventory, valid address, and maximum budget
- treats colours, style cues, accessories, brand hints, and delivery timing as ranking preferences or warnings where possible
- uses deterministic catalogue matching first, then Gemini/AI scoring when configured for ranking and copy refinement
- returns `status`, `reasonCode`, `stageCounts`, warnings, ranked combinations, selected products, total estimated price, and occasion theme

No-result responses still return `200` with `status: "no_results"` when the route is valid but the catalogue cannot satisfy the request. Use `reasonCode` and `stageCounts` to show recovery actions in the frontend.

Catalogue diagnostics:

- `cd server && ../.venv/bin/python -m app.scripts.audit_catalogue`
- `cd server && ../.venv/bin/python -m app.scripts.repair_catalogue_values --apply`

The repair script is dry-run by default unless `--apply` is supplied.

## Profile

### `GET /profile/me`

Returns the authenticated user profile and resolved default address.

### `PATCH /profile/me`

Updates:

- `name`
- `email`
- `phone`
- `preferredSizes`
- `preferredColours`
- `preferredStyles`
- `preferredBrands`

### `POST /profile/me/addresses`

Adds an address for the authenticated user.

### `PATCH /profile/me/addresses/{address_id}`

Edits one of the authenticated user’s own addresses.

### `DELETE /profile/me/addresses/{address_id}`

Deletes an address. If the address is currently default, a `replacementAddressId` must be supplied unless another default is set first.

### `POST /profile/me/addresses/default`

Sets the default address used by future moment flows.

## Products

### `GET /products`

Returns a paginated product list.

Supported query parameters:

- `page`
- `pageSize`
- `search`
- `occasion`
- `category`
- `accessoryCategory`
- `colour`
- `colourFamily`
- `size`
- `minPrice`
- `maxPrice`
- `minRating`
- `brand`
- `style`
- `sort`

Supported sort values:

- `newest`
- `price_asc`
- `price_desc`
- `rating_desc`

Pagination metadata includes:

- `page`
- `pageSize`
- `total`
- `totalPages`
- `hasNextPage`
- `hasPreviousPage`

### `GET /products/{slug}`

Returns a fully typed product detail response with variants, image metadata, style metadata, and inventory records for the product SKUs.

### `GET /products/{product_id}/reviews`

Returns paginated reviews for a product.

### `POST /products/{product_id}/reviews`

Creates a review for the authenticated user only.

Rules enforced:

- ratings must be between `1` and `5`
- invalid product IDs are rejected
- users cannot submit a review on behalf of another user
- users cannot create a review for the same product twice
- product rating aggregates are recalculated by the backend

### `PATCH /reviews/{review_id}`

Updates the authenticated user’s own review and recalculates product rating aggregates.

### `DELETE /reviews/{review_id}`

Deletes the authenticated user’s own review and recalculates product rating aggregates.

## Occasions

### `GET /occasions`

Returns the active occasion catalogue.

## Admin

All `/admin/*` routes require a user with role `ADMIN`.

### `GET /admin/products`

Returns the full product catalogue for admin editing.

### `POST /admin/products`

Creates a product with real catalogue persistence.

### `PATCH /admin/products/{product_id}`

Updates product metadata or disables a product via `isActive`.

### `PATCH /admin/products/{product_id}/variants`

Replaces the saved product variant list.

### `POST /admin/products/{product_id}/images`

Uploads a product image through FastAPI `UploadFile` and the Cloudinary image service.

Behavior:

- validates MIME type
- rejects oversized files
- stores `secure_url`, `public_id`, `width`, `height`, and `format`
- produces optimized thumbnail, card, and hero URLs

### `PATCH /admin/inventory/{sku}`

Creates or updates inventory for one SKU.

### `GET /admin/delivery-rules`

Returns all delivery rules.

### `PUT /admin/delivery-rules`

Creates or updates one delivery rule.

### `PATCH /admin/occasions/{occasion_id}`

Updates an occasion theme record.

### `POST /admin/occasions/{occasion_id}/image`

Uploads a replacement occasion hero image.

### `GET /admin/homepage/carousel`

Returns all homepage carousel slides.

### `PUT /admin/homepage/carousel`

Creates or updates one homepage slide.

### `POST /admin/homepage/carousel/{slide_id}/image`

Uploads a replacement homepage carousel image.

## Accepted Image Sources

Documented allowed image inputs for the project are:

- Original images
- AI-generated catalogue images
- Properly licensed fashion datasets
- Images for which the project owner has permission

## Seed Command

Run:

```bash
cd server && python3 -m app.scripts.seed
```

Behavior:

- validates all JSON files with Pydantic before insertion
- uses upserts for idempotent seeding
- creates MongoDB indexes
- detects duplicate product slugs and SKUs
- verifies inventory SKUs belong to seeded product variants
- verifies reviews reference valid products and seeded users
- verifies delivery rules use supported cities
- seeds homepage carousel slides
- only clears development data when `SEED_ALLOW_RESET=true`
- refuses destructive reset behavior in production mode
