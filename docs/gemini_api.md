# GeminiAI API Context

This file is generated automatically from the FastAPI OpenAPI schema.

API title: Myntra Moments API
API version: 0.2.0

## Endpoints

### GET /api/health

Health Check

Responses:
- 200: Successful Response

### POST /api/auth/register

Register User

Responses:
- 201: Successful Response
- 422: Validation Error

### POST /api/auth/login

Login User

Responses:
- 200: Successful Response
- 422: Validation Error

### POST /api/auth/logout

Logout User

Responses:
- 200: Successful Response

### GET /api/auth/me

Current User

Responses:
- 200: Successful Response
- 422: Validation Error

### GET /api/profile/me

Profile Me

Responses:
- 200: Successful Response
- 422: Validation Error

### GET /api/products

List Products

Responses:
- 200: Successful Response
- 422: Validation Error

### GET /api/products/{slug}

Get Product Detail

Responses:
- 200: Successful Response
- 422: Validation Error

### GET /api/products/{product_id}/reviews

Get Product Reviews

Responses:
- 200: Successful Response
- 422: Validation Error

### POST /api/products/{product_id}/reviews

Create Product Review

Responses:
- 201: Successful Response
- 422: Validation Error

### PATCH /api/reviews/{review_id}

Update Review

Responses:
- 200: Successful Response
- 422: Validation Error

### DELETE /api/reviews/{review_id}

Delete Review

Responses:
- 200: Successful Response
- 422: Validation Error

### GET /api/occasions

List Occasions

Responses:
- 200: Successful Response

### GET /

Root

Responses:
- 200: Successful Response
