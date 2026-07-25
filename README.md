# Myntra Moments

Myntra Moments is a full-stack monorepo for occasion-based outfit discovery, with a React frontend and a FastAPI backend designed around recommendation-friendly catalogue metadata, profile-driven styling preferences, and admin-managed catalogue imagery.

## Stack

- Frontend: React, Vite, React Router, JavaScript
- Backend: FastAPI, PyMongo async API, Pydantic v2, pydantic-settings
- Auth: JWT in secure httpOnly cookies with `pwdlib[argon2]`
- Data: MongoDB Atlas-compatible collections, indexes, and seed pipeline
- Media: Cloudinary Python SDK with optimized image metadata persisted in MongoDB
- Tests: Pytest, HTTPX, Vitest, Testing Library

## Project Structure

- `client/`: React frontend
- `server/`: FastAPI backend
- `seed/`: validated catalogue, review, inventory, delivery, occasion, homepage, and user seed data
- `docs/`: API and generated GeminiAI docs

## Run Locally

1. Copy [client/.env.example](/Users/varimadudeja/VD28/myntra_moments/client/.env.example) to `client/.env`.
2. Copy [server/.env.example](/Users/varimadudeja/VD28/myntra_moments/server/.env.example) to `server/.env`.
3. Install root and frontend packages:
   - `npm install`
   - `cd client && npm install`
4. Install backend packages:
   - `cd server && ../.venv/bin/python -m pip install -r requirements.txt`
5. Seed development data if needed:
   - `cd server && python3 -m app.scripts.seed`
6. Start both apps:
   - `npm run dev`

## Important Commands

- `npm run dev`: run Vite and FastAPI together
- `npm run test`: run backend and frontend tests
- `npm run test:server`: run backend pytest
- `npm run test:client`: run frontend Vitest
- `npm run lint`: run frontend ESLint
- `npm run lint:server`: run Ruff lint checks for the backend
- `npm run format:check:server`: run Ruff formatting checks for the backend
- `npm run build`: build the frontend for production
- `npm run docs:gemini`: regenerate GeminiAI-facing API docs from FastAPI OpenAPI

## Feature Highlights

- Polished authenticated homepage with backend-driven hero carousel, occasion cards, featured products, saved moment callout, and responsive footer
- Protected five-step Moment Builder with draft restoration, dynamic occasion themes, AI-assisted preference extraction, and backend-generated recommendations
- Protected profile management for contact details, style preferences, brands, multiple addresses, and default-address rules
- ADMIN-only catalogue tools for product creation, image upload, inventory updates, occasion theme edits, homepage slide management, and delivery-rule updates
- FastAPI lifespan-managed MongoDB client stored in application state
- Centralized exception handling, typed request and response validation, security headers, CORS from environment variables, sanitized request logging, and auth rate limiting
- Environment-aware cookie settings with secure and same-site support for local development and production
- Cloudinary image service with MIME validation, size validation, optimized delivery URLs, safe replacement, and metadata persistence

## Accepted Image Sources

Use only:

- Original images
- AI-generated catalogue images
- Properly licensed fashion datasets
- Images for which the project owner has permission

The frontend also includes a consistent placeholder product image fallback for missing or failed media.

## Seed Data

The seed bundle includes products, accessories, inventory, reviews, delivery rules, occasions, homepage carousel slides, and development users. The seed command is idempotent, validates payloads with Pydantic, uses upserts, detects duplicate slugs and SKUs, verifies cross-file relationships, and only clears development data when `SEED_ALLOW_RESET=true`.

## Catalogue Image Uploads

Seed products use local category-specific fallback artwork until licensed catalogue images are provided. To upload owned product images, add entries to [seed/image-manifest.json](/Users/varimadudeja/VD28/myntra_moments/seed/image-manifest.json), place the files under `seed/images/products/`, configure Cloudinary in `server/.env`, then run:

- `cd server && python3 -m app.scripts.upload_seed_images`
- `cd server && python3 -m app.scripts.upload_seed_images --overwrite` to intentionally replace existing Cloudinary assets

The upload script refuses the Cloudinary `demo` cloud, validates file paths and MIME types, stores returned metadata in MongoDB, and is safe to rerun without `--overwrite`.

## Current Auth Note

The existing registration, session restoration, logout, profile, and protected frontend flow remain intact. Login still exists on the backend for completeness, but the current frontend phase remains registration-first by design.

See [docs/api.md](/Users/varimadudeja/VD28/myntra_moments/docs/api.md) and [docs/gemini_api.md](/Users/varimadudeja/VD28/myntra_moments/docs/gemini_api.md) for endpoint documentation.
