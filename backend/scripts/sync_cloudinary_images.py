from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
import tempfile
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVER_DIR = ROOT_DIR / "server"
SEED_PRODUCTS_PATH = ROOT_DIR / "seed" / "products.json"
SEED_OCCASIONS_PATH = ROOT_DIR / "seed" / "occasions.json"
MANIFEST_PATH = ROOT_DIR / "backend" / "data" / "cloudinary-image-manifest.json"
IMAGE_DIR = ROOT_DIR / "seed" / "images"
BACKUP_DIR = ROOT_DIR / "backend" / "data" / "backups"
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
PRODUCT_PUBLIC_FOLDERS = ("myntra-moments/products",)
PREFERRED_OCCASION_ASSET_FOLDER = "myntra-moments/occasion-covers"
OCCASION_PUBLIC_FOLDERS = (
    PREFERRED_OCCASION_ASSET_FOLDER,
    "myntra-moments/occasions",
    "myntra_moments",
    "myntra-moments",
)
PRODUCT_IMAGE_SIZES = {
    "thumbnail": {"width": 240, "height": 320, "crop": "fill"},
    "card": {"width": 720, "height": 960, "crop": "fill"},
    "hero": {"width": 1400, "height": 900, "crop": "fill"},
    "detail": {"width": 1000, "height": 1400, "crop": "limit"},
}
OCCASION_IMAGE_SIZES = {
    "thumbnail": {"width": 320, "height": 400, "crop": "fill"},
    "card": {"width": 720, "height": 900, "crop": "fill"},
    "hero": {"width": 1400, "height": 900, "crop": "fill"},
    "detail": {"width": 1200, "height": 1500, "crop": "limit"},
}
EXPECTED_PRODUCT_COUNT = 368
GENDER_COVER_ORDER = [
    ("wedding", "Wedding"),
    ("interview", "Interview"),
    ("fest", "College Fest"),
    ("vacation", "Vacation"),
    ("date-night", "Date Night"),
    ("casual", "Casual"),
]
GENDER_LABELS = ("Women", "Men")
EXPECTED_PREFERRED_OCCASION_PUBLIC_IDS = {
    "occasion-wedding-women": "occasion-wedding-women-cover_ojmxmy",
    "occasion-wedding-men": "occasion-wedding-men-cover_lkkqt9",
    "occasion-interview-women": "occasion-interview-women-cover_ewa1tk",
    "occasion-interview-men": "occasion-interview-men-cover_kseccw",
    "occasion-fest-women": "occasion-fest-women-cover_i8iswn",
    "occasion-fest-men": "occasion-fest-men-cover_aalycz",
    "occasion-vacation-women": "occasion-vacation-women-cover_t3twd7",
    "occasion-vacation-men": "occasion-vacation-men-cover_tpvt7j",
    "occasion-date-night-women": "occasion-date-night-women-cover_brjilc",
    "occasion-date-night-men": "occasion-date-night-men-cover_hahiag",
    "occasion-casual-women": "occasion-casual-women-cover_fbu8qw",
    "occasion-casual-men": "occasion-casual-men-cover_lfe8ni",
}

sys.path.insert(0, str(SERVER_DIR))
load_dotenv(SERVER_DIR / ".env")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        json.dump(payload, temp, indent=2)
        temp.write("\n")
        temp_path = Path(temp.name)
    temp_path.replace(path)


def backup_file(path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = BACKUP_DIR / f"{path.stem}-{stamp}{path.suffix}"
    shutil.copy2(path, backup_path)
    if not backup_path.exists():
        raise RuntimeError(f"Backup creation failed for {path}")
    return backup_path


def create_backups_once(*paths: Path) -> dict[Path, Path]:
    backups: dict[Path, Path] = {}
    for path in paths:
        backups[path] = backup_file(path)
    return backups


def configure_cloudinary() -> None:
    import cloudinary

    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME", "")
    api_key = os.getenv("CLOUDINARY_API_KEY", "")
    api_secret = os.getenv("CLOUDINARY_API_SECRET", "")
    if cloud_name == "demo":
        raise RuntimeError("Refusing to upload to Cloudinary demo cloud.")
    if not cloud_name or not api_key or not api_secret:
        raise RuntimeError("Cloudinary environment variables are incomplete.")
    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )


def upload_image(file_path: Path, public_id: str) -> str:
    import cloudinary.uploader

    result = cloudinary.uploader.upload(
        str(file_path),
        public_id=public_id,
        overwrite=True,
        resource_type="image",
    )
    return result["secure_url"]


def delivery_url(public_id: str) -> str:
    from cloudinary.utils import cloudinary_url

    url, _ = cloudinary_url(
        public_id,
        secure=True,
        fetch_format="auto",
        quality="auto",
    )
    return url


def optimized_urls(public_id: str, *, image_kind: str = "product") -> dict:
    from cloudinary.utils import cloudinary_url

    sizes = PRODUCT_IMAGE_SIZES if image_kind == "product" else OCCASION_IMAGE_SIZES
    urls = {}
    for key, size in sizes.items():
        url, _ = cloudinary_url(
            public_id,
            secure=True,
            fetch_format="auto",
            quality="auto",
            width=size["width"],
            height=size["height"],
            crop=size["crop"],
        )
        urls[key] = url
    return urls


def manifest_entry_is_ready(entry: dict) -> bool:
    return entry.get("status") == "ready" and bool(entry.get("cloudinaryUrl"))


def metadata_is_complete(image_or_entry: dict) -> bool:
    optimized = image_or_entry.get("optimizedUrls") or {}
    return all(
        [
            bool(image_or_entry.get("publicId")),
            bool(image_or_entry.get("url") or image_or_entry.get("cloudinaryUrl")),
            image_or_entry.get("width") is not None,
            image_or_entry.get("height") is not None,
            bool(image_or_entry.get("format")),
            bool(optimized.get("thumbnail")),
            bool(optimized.get("card")),
            bool(optimized.get("hero")),
            bool(optimized.get("detail")),
            bool(image_or_entry.get("thumbnailUrl")),
            bool(image_or_entry.get("cardUrl")),
            bool(image_or_entry.get("detailUrl")),
        ]
    )


def is_product_entry(entry: dict) -> bool:
    return str(entry.get("productId", "")).startswith("prod-")


def is_default_occasion_entry(entry: dict) -> bool:
    product_id = str(entry.get("productId", ""))
    return product_id in {"occasion-wedding", "occasion-interview"}


def is_gender_cover_entry(entry: dict) -> bool:
    product_id = str(entry.get("productId", ""))
    return product_id.startswith("occasion-") and product_id.endswith(("-women", "-men"))


def occasion_slug_and_gender(product_id: str) -> tuple[str, str] | None:
    parts = product_id.split("-")
    if len(parts) < 3 or parts[0] != "occasion":
        return None
    gender_token = parts[-1]
    if gender_token == "women":
        gender = "Women"
    elif gender_token == "men":
        gender = "Men"
    else:
        return None
    slug = "-".join(parts[1:-1])
    return slug, gender


def gender_cover_specs() -> list[dict]:
    specs: list[dict] = []
    for slug, label in GENDER_COVER_ORDER:
        for gender in GENDER_LABELS:
            gender_slug = gender.lower()
            specs.append(
                {
                    "productId": f"occasion-{slug}-{gender_slug}",
                    "productName": f"{label} {gender} cover image",
                    "category": "Occasions",
                    "expectedFilename": f"occasion-{slug}-{gender_slug}-cover.jpg",
                    "prefix": f"occasion-{slug}-{gender_slug}-cover",
                    "occasionId": f"occasion-{slug}",
                    "occasionName": label,
                    "gender": gender,
                    "alt": f"{'Woman' if gender == 'Women' else 'Man'} styled for the {label} moment",
                }
            )
    return specs


def ensure_gender_cover_entries(manifest: list[dict]) -> None:
    existing = {entry["productId"] for entry in manifest}
    for spec in gender_cover_specs():
        if spec["productId"] in existing:
            continue
        manifest.append(
            {
                "productId": spec["productId"],
                "productName": spec["productName"],
                "category": "Occasions",
                "expectedFilename": spec["expectedFilename"],
                "publicId": "",
                "cloudinaryUrl": "",
                "status": "pending",
            }
        )


def validate_manifest(manifest: list[dict]) -> None:
    product_entries = [entry for entry in manifest if is_product_entry(entry)]
    if len(product_entries) != EXPECTED_PRODUCT_COUNT:
        raise RuntimeError(
            f"Expected {EXPECTED_PRODUCT_COUNT} product entries in manifest, found {len(product_entries)}."
        )

    product_ids = [entry["productId"] for entry in product_entries]
    duplicate_products = sorted({item for item in product_ids if product_ids.count(item) > 1})
    if duplicate_products:
        raise RuntimeError(f"Duplicate product manifest entries found: {', '.join(duplicate_products)}")

    blank_expected = sorted(
        entry["productId"] for entry in manifest if not str(entry.get("expectedFilename", "")).strip()
    )
    if blank_expected:
        raise RuntimeError(
            f"Manifest contains blank expectedFilename values for: {', '.join(blank_expected)}"
        )

    by_id = {entry["productId"]: entry for entry in manifest}
    if by_id.get("prod-203", {}).get("expectedFilename") != "prod-203-main.jpg":
        raise RuntimeError("prod-203 expectedFilename must be prod-203-main.jpg")
    if by_id.get("prod-233", {}).get("expectedFilename") != "prod-233-main.jpg":
        raise RuntimeError("prod-233 expectedFilename must be prod-233-main.jpg")


def product_filename_stem(entry: dict) -> str | None:
    product_id = entry.get("productId", "")
    if not product_id.startswith("prod-"):
        return None
    return f"{product_id}-main"


def build_local_image_index() -> dict[str, Path]:
    indexed: dict[str, Path] = {}
    for path in IMAGE_DIR.iterdir():
        if not path.is_file():
            continue
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        indexed.setdefault(path.stem.lower(), path)
    return indexed


def verify_local_cover_files(image_index: dict[str, Path]) -> list[str]:
    missing = []
    for spec in gender_cover_specs():
        if spec["prefix"].lower() not in image_index:
            missing.append(spec["expectedFilename"])
    return missing


def local_image_for_entry(entry: dict, image_index: dict[str, Path]) -> Path | None:
    stem = product_filename_stem(entry)
    if stem:
        return image_index.get(stem.lower())
    expected = str(entry.get("expectedFilename", "")).strip()
    if not expected:
        return None
    return image_index.get(Path(expected).stem.lower())


def resource_match_tokens(resource: dict) -> list[str]:
    public_id = str(resource.get("public_id", "")).strip()
    secure_url = str(resource.get("secure_url", "")).strip()
    return [
        str(resource.get("filename", "")).strip(),
        str(resource.get("display_name", "")).strip(),
        public_id,
        Path(public_id).name,
        Path(secure_url).stem,
        str(resource.get("asset_folder", "")).strip(),
    ]


def resource_matches_prefix(resource: dict, prefix: str) -> bool:
    return any(token.startswith(prefix) for token in resource_match_tokens(resource) if token)


def exact_resource_match(resource: dict, prefix: str) -> bool:
    normalized = {token for token in resource_match_tokens(resource) if token}
    return prefix in normalized


def resource_asset_folder(resource: dict) -> str:
    return str(resource.get("asset_folder", "")).strip()


def resources_by_search_expressions(prefix: str, folders: tuple[str, ...]) -> list[dict]:
    import cloudinary.search

    expressions = [
        f"filename:{prefix}*",
        f"display_name:{prefix}*",
        f"public_id:{prefix}*",
        f"public_id:*{prefix}*",
    ]
    for folder in folders:
        expressions.extend(
            [
                f'asset_folder="{folder}" AND filename:{prefix}*',
                f'asset_folder="{folder}" AND display_name:{prefix}*',
                f'asset_folder="{folder}" AND public_id:{prefix}*',
                f'asset_folder="{folder}" AND public_id:*{prefix}*',
            ]
        )
    resources: list[dict] = []
    seen: set[str] = set()
    for expression in expressions:
        try:
            result = (
                cloudinary.Search()
                .expression(expression)
                .sort_by("created_at", "desc")
                .max_results(50)
                .execute()
            )
        except Exception:
            continue
        for resource in result.get("resources", []):
            public_id = resource.get("public_id")
            if public_id and public_id not in seen:
                seen.add(public_id)
                resources.append(resource)
    return resources


def resources_by_admin_prefixes(prefix: str, folders: tuple[str, ...]) -> list[dict]:
    import cloudinary.api

    resources: list[dict] = []
    seen: set[str] = set()
    prefixes = [prefix, *[f"{folder}/{prefix}" for folder in folders]]
    for public_id_prefix in prefixes:
        try:
            result = cloudinary.api.resources(
                resource_type="image",
                type="upload",
                prefix=public_id_prefix,
                max_results=100,
            )
        except Exception:
            continue
        for resource in result.get("resources", []):
            public_id = resource.get("public_id")
            if public_id and public_id not in seen:
                seen.add(public_id)
                resources.append(resource)
    return resources


def resources_by_root_scan(prefix: str, *, max_results: int = 100) -> list[dict]:
    import cloudinary.api

    try:
        result = cloudinary.api.resources(
            resource_type="image",
            type="upload",
            max_results=max_results,
            prefix=prefix,
        )
    except Exception:
        return []
    return [resource for resource in result.get("resources", []) if resource_matches_prefix(resource, prefix)]


def occasion_cover_candidates(prefix: str) -> list[dict]:
    import cloudinary.search

    expressions = [
        f'asset_folder="{PREFERRED_OCCASION_ASSET_FOLDER}" AND public_id:*{prefix}*',
        f'asset_folder="{PREFERRED_OCCASION_ASSET_FOLDER}" AND filename:{prefix}*',
        f'asset_folder="{PREFERRED_OCCASION_ASSET_FOLDER}" AND display_name:{prefix}*',
        f"public_id:*{prefix}*",
        f"filename:{prefix}*",
        f"display_name:{prefix}*",
    ]
    resources: list[dict] = []
    seen: set[str] = set()
    for expression in expressions:
        try:
            result = (
                cloudinary.search.Search()
                .expression(expression)
                .sort_by("created_at", "desc")
                .max_results(20)
                .execute()
            )
        except Exception:
            continue
        for resource in result.get("resources", []):
            public_id = resource.get("public_id")
            if public_id and public_id not in seen and resource_matches_prefix(resource, prefix):
                seen.add(public_id)
                resources.append(resource)
    return resources


def expected_preferred_occasion_resource(entry: dict, prefix: str) -> list[dict]:
    import cloudinary.api

    expected_public_id = EXPECTED_PREFERRED_OCCASION_PUBLIC_IDS.get(entry.get("productId", ""))
    if not expected_public_id:
        return []
    try:
        resource = cloudinary.api.resource(
            expected_public_id,
            resource_type="image",
            type="upload",
        )
    except Exception:
        return []
    if resource_asset_folder(resource) != PREFERRED_OCCASION_ASSET_FOLDER:
        return []
    if not resource_matches_prefix(resource, prefix):
        return []
    return [resource]


def resources_by_asset_folder(prefix: str, folders: tuple[str, ...]) -> list[dict]:
    import cloudinary.api

    resources: list[dict] = []
    seen: set[str] = set()
    for folder in folders:
        try:
            result = cloudinary.api.resources_by_asset_folder(
                folder,
                resource_type="image",
                max_results=100,
            )
        except Exception:
            continue
        for resource in result.get("resources", []):
            public_id = resource.get("public_id")
            if public_id and public_id not in seen and resource_matches_prefix(resource, prefix):
                seen.add(public_id)
                resources.append(resource)
    return resources


def recent_resources_matching(prefix: str, *, page_limit: int = 10) -> list[dict]:
    import cloudinary.api

    resources: list[dict] = []
    seen: set[str] = set()
    next_cursor: str | None = None
    for _ in range(page_limit):
        kwargs = {"resource_type": "image", "type": "upload", "max_results": 100}
        if next_cursor:
            kwargs["next_cursor"] = next_cursor
        try:
            result = cloudinary.api.resources(**kwargs)
        except Exception:
            break
        for resource in result.get("resources", []):
            public_id = resource.get("public_id")
            if public_id and public_id not in seen and resource_matches_prefix(resource, prefix):
                seen.add(public_id)
                resources.append(resource)
        next_cursor = result.get("next_cursor")
        if not next_cursor:
            break
    return resources


def dedupe_resources(resources: list[dict]) -> list[dict]:
    deduped = []
    seen = set()
    for resource in resources:
        public_id = resource.get("public_id")
        if public_id and public_id not in seen:
            seen.add(public_id)
            deduped.append(resource)
    return deduped


def resource_summary(resource: dict) -> dict:
    return {
        "public_id": resource.get("public_id"),
        "filename": resource.get("filename"),
        "display_name": resource.get("display_name"),
        "asset_folder": resource.get("asset_folder"),
        "created_at": resource.get("created_at"),
        "secure_url": resource.get("secure_url"),
    }


def choose_best_matching_resource(resources: list[dict], prefix: str) -> tuple[dict | None, list[str]]:
    matches = [resource for resource in resources if resource_matches_prefix(resource, prefix)]
    if not matches:
        return None, []

    preferred_folder_matches = [
        resource
        for resource in matches
        if resource_asset_folder(resource) == PREFERRED_OCCASION_ASSET_FOLDER
    ]
    if preferred_folder_matches:
        if len(preferred_folder_matches) == 1:
            return preferred_folder_matches[0], []
        preferred_folder_matches.sort(
            key=lambda resource: resource.get("created_at", ""), reverse=True
        )
        return (
            preferred_folder_matches[0],
            [resource["public_id"] for resource in preferred_folder_matches],
        )

    root_matches = [resource for resource in matches if not resource_asset_folder(resource)]
    if len(root_matches) == 1:
        return root_matches[0], []
    if len(root_matches) > 1:
        root_matches.sort(key=lambda resource: resource.get("created_at", ""), reverse=True)
        return root_matches[0], [resource["public_id"] for resource in root_matches]

    exact_matches = [resource for resource in matches if exact_resource_match(resource, prefix)]
    if len(exact_matches) > 1:
        exact_matches.sort(key=lambda resource: resource.get("created_at", ""), reverse=True)
        return exact_matches[0], [resource["public_id"] for resource in exact_matches]
    if len(exact_matches) == 1:
        return exact_matches[0], []

    matches.sort(key=lambda resource: resource.get("created_at", ""), reverse=True)
    ambiguous = [resource["public_id"] for resource in matches]
    return matches[0], ambiguous if len(matches) > 1 else []


def asset_prefix_for_entry(entry: dict) -> str | None:
    if is_product_entry(entry):
        return product_filename_stem(entry)
    expected = str(entry.get("expectedFilename", "")).strip()
    return Path(expected).stem if expected else None


def gather_existing_asset_candidates(entry: dict) -> tuple[str | None, list[dict]]:
    import cloudinary.api

    public_id = str(entry.get("publicId", "")).strip()
    if public_id:
        try:
            resource = cloudinary.api.resource(public_id, resource_type="image", type="upload")
            if resource:
                return public_id, [resource]
        except Exception:
            pass

    prefix = asset_prefix_for_entry(entry)
    if not prefix and public_id:
        prefix = Path(public_id).name.split("_")[0]
    if not prefix:
        return None, []

    if is_gender_cover_entry(entry):
        verified = expected_preferred_occasion_resource(entry, prefix)
        if verified:
            return prefix, verified
        return prefix, occasion_cover_candidates(prefix)

    folders = PRODUCT_PUBLIC_FOLDERS if is_product_entry(entry) else OCCASION_PUBLIC_FOLDERS
    resources = [
        *resources_by_search_expressions(prefix, folders),
        *resources_by_admin_prefixes(prefix, folders),
        *resources_by_asset_folder(prefix, folders),
    ]
    if is_product_entry(entry):
        resources.extend(recent_resources_matching(prefix))
    else:
        resources.extend(resources_by_root_scan(prefix))
    resources = dedupe_resources(resources)
    return prefix, resources


def find_existing_asset(entry: dict) -> tuple[dict | None, list[str]]:
    prefix, resources = gather_existing_asset_candidates(entry)
    if not prefix:
        return None, []
    return choose_best_matching_resource(resources, prefix)


def choose_existing_asset_from_candidates(entry: dict) -> tuple[dict | None, list[str], str | None, list[dict]]:
    prefix, resources = gather_existing_asset_candidates(entry)
    if not prefix:
        return None, [], None, []
    resource, ambiguous_ids = choose_best_matching_resource(resources, prefix)
    return resource, ambiguous_ids, prefix, resources


def apply_asset_to_manifest_entry(entry: dict, resource: dict, *, image_kind: str) -> None:
    entry["publicId"] = resource["public_id"]
    entry["cloudinaryUrl"] = resource["secure_url"]
    entry["status"] = "ready"
    entry["width"] = resource.get("width")
    entry["height"] = resource.get("height")
    entry["format"] = resource.get("format")
    entry["optimizedUrls"] = optimized_urls(resource["public_id"], image_kind=image_kind)


def apply_asset_to_product_image(image: dict, resource: dict) -> None:
    urls = optimized_urls(resource["public_id"], image_kind="product")
    authoritative_url = resource.get("secure_url") or image.get("url") or ""
    image["url"] = authoritative_url
    image["publicId"] = resource["public_id"]
    image["imageStatus"] = "ready"
    image["width"] = resource.get("width")
    image["height"] = resource.get("height")
    image["format"] = resource.get("format")
    image["optimizedUrls"] = urls
    image["thumbnailUrl"] = urls["thumbnail"]
    image["cardUrl"] = urls["card"]
    image["detailUrl"] = urls["detail"]


def apply_asset_to_occasion_image(image: dict, resource: dict, *, alt: str) -> None:
    urls = optimized_urls(resource["public_id"], image_kind="occasion")
    image["url"] = resource.get("secure_url") or image.get("url") or ""
    image["publicId"] = resource["public_id"]
    image["alt"] = alt
    image["isPrimary"] = True
    image["imageStatus"] = "ready"
    image["width"] = resource.get("width")
    image["height"] = resource.get("height")
    image["format"] = resource.get("format")
    image["optimizedUrls"] = urls
    image["thumbnailUrl"] = urls["thumbnail"]
    image["cardUrl"] = urls["card"]
    image["detailUrl"] = urls["detail"]


def report_unmatched_files(manifest: list[dict], image_index: dict[str, Path]) -> list[str]:
    expected = {
        entry["expectedFilename"]
        for entry in manifest
        if str(entry.get("expectedFilename", "")).strip()
    }
    files = {path.name for path in image_index.values()}
    return sorted(files - expected)


def update_seed_payloads(
    manifest: list[dict],
    *,
    update_products: bool = True,
    update_occasions: bool = True,
) -> tuple[list[dict], list[dict]]:
    products = load_json(SEED_PRODUCTS_PATH)
    occasions = load_json(SEED_OCCASIONS_PATH)
    manifest_by_product = {entry["productId"]: entry for entry in manifest}
    cover_specs = {spec["productId"]: spec for spec in gender_cover_specs()}

    if update_products:
        for product in products:
            entry = manifest_by_product.get(product["id"])
            if not entry or not entry.get("cloudinaryUrl"):
                continue
            image = product.setdefault("images", [{}])[0]
            resource = {
                "public_id": entry["publicId"],
                "secure_url": entry["cloudinaryUrl"],
                "width": entry.get("width"),
                "height": entry.get("height"),
                "format": entry.get("format"),
            }
            apply_asset_to_product_image(image, resource)

    if update_occasions:
        for occasion in occasions:
            if occasion.get("id") == "occasion-wedding":
                hero = manifest_by_product.get("occasion-wedding")
                if hero and hero.get("cloudinaryUrl"):
                    resource = {
                        "public_id": hero["publicId"],
                        "secure_url": hero["cloudinaryUrl"],
                        "width": hero.get("width"),
                        "height": hero.get("height"),
                        "format": hero.get("format"),
                    }
                    apply_asset_to_occasion_image(
                        occasion.setdefault("heroImage", {}),
                        resource,
                        alt=occasion.get("heroImage", {}).get(
                            "alt", "Wedding occasion artwork"
                        ),
                    )
            if occasion.get("id") == "occasion-interview":
                hero = manifest_by_product.get("occasion-interview")
                if hero and hero.get("cloudinaryUrl"):
                    resource = {
                        "public_id": hero["publicId"],
                        "secure_url": hero["cloudinaryUrl"],
                        "width": hero.get("width"),
                        "height": hero.get("height"),
                        "format": hero.get("format"),
                    }
                    apply_asset_to_occasion_image(
                        occasion.setdefault("heroImage", {}),
                        resource,
                        alt=occasion.get("heroImage", {}).get(
                            "alt", "Interview occasion artwork"
                        ),
                    )

            hero_images = deepcopy(occasion.get("heroImages") or {})
            for gender in GENDER_LABELS:
                hero_images.setdefault(gender, None)

            for spec in cover_specs.values():
                if spec["occasionId"] != occasion.get("id"):
                    continue
                entry = manifest_by_product.get(spec["productId"])
                if not entry or not entry.get("cloudinaryUrl"):
                    continue
                resource = {
                    "public_id": entry["publicId"],
                    "secure_url": entry["cloudinaryUrl"],
                    "width": entry.get("width"),
                    "height": entry.get("height"),
                    "format": entry.get("format"),
                }
                image = hero_images.get(spec["gender"]) or {}
                apply_asset_to_occasion_image(image, resource, alt=spec["alt"])
                hero_images[spec["gender"]] = image
            occasion["heroImages"] = hero_images

    return products, occasions


def validate_synced_occasion_covers(occasions: list[dict]) -> None:
    missing: list[str] = []
    for occasion in occasions:
        if not occasion.get("isActive", True):
            continue
        hero_images = occasion.get("heroImages") or {}
        for gender in GENDER_LABELS:
            image = hero_images.get(gender)
            if not image:
                missing.append(f"{occasion.get('slug')}:{gender}")
                continue
            if image.get("imageStatus") != "ready" or not image.get("publicId") or not image.get("url"):
                missing.append(f"{occasion.get('slug')}:{gender}")
    if missing:
        raise RuntimeError(
            "Cover synchronization left active occasion heroImages incomplete: "
            + ", ".join(missing)
        )


async def sync_mongodb(
    products: list[dict],
    occasions: list[dict],
    *,
    sync_products: bool = True,
    sync_occasions: bool = True,
) -> None:
    from pymongo import AsyncMongoClient

    mongo_uri = os.getenv("MONGODB_URI") or os.getenv("MONGO_URI")
    database_name = os.getenv("MONGODB_DB_NAME", "myntra_moments")
    if not mongo_uri:
        raise RuntimeError("MONGODB_URI is required for --sync-mongodb.")
    client = AsyncMongoClient(mongo_uri)
    try:
        database = client[database_name]
        product_matches = 0
        occasion_matches = 0
        if sync_products:
            for product in products:
                if product["id"].startswith("prod-") and not product.get("images"):
                    continue
                result = await database.products.update_one(
                    {"$or": [{"_id": product["id"]}, {"id": product["id"]}]},
                    {"$set": {"images": product.get("images", [])}},
                    upsert=False,
                )
                product_matches += result.matched_count
        if sync_occasions:
            for occasion in occasions:
                result = await database.occasions.update_one(
                    {
                        "$or": [
                            {"_id": occasion["id"]},
                            {"id": occasion["id"]},
                            {"slug": occasion["slug"]},
                        ]
                    },
                    {
                        "$set": {
                            "heroImage": occasion.get("heroImage"),
                            "heroImages": occasion.get("heroImages"),
                        }
                    },
                    upsert=False,
                )
                occasion_matches += result.matched_count
        print(f"mongodb image sync matched products={product_matches} occasions={occasion_matches}")
    finally:
        await client.close()


def should_skip_entry(entry: dict, *, overwrite: bool, sync_occasion_covers: bool) -> bool:
    if sync_occasion_covers:
        return not is_gender_cover_entry(entry)
    return False


def sync_manifest(
    manifest: list[dict],
    *,
    dry_run: bool,
    link_existing: bool,
    overwrite: bool,
    repair_metadata: bool,
    sync_occasion_covers: bool,
    debug_cover_lookup: bool = False,
    image_index: dict[str, Path],
) -> dict:
    summary = {
        "missing": [],
        "uploaded": [],
        "skipped": [],
        "linked": [],
        "found": [],
        "repaired": [],
        "already_complete": [],
        "failed": [],
        "incomplete": [],
        "ambiguous": [],
        "linked_public_ids": [],
        "covers": {"linked": [], "already_linked": [], "missing": [], "ambiguous": [], "failed": []},
        "cover_debug": [],
        "products_changed": False,
        "occasions_changed": False,
    }

    for entry in manifest:
        if repair_metadata:
            if not is_product_entry(entry):
                summary["skipped"].append(entry.get("productId", ""))
                continue
            if metadata_is_complete(
                {
                    "publicId": entry.get("publicId"),
                    "cloudinaryUrl": entry.get("cloudinaryUrl"),
                    "width": entry.get("width"),
                    "height": entry.get("height"),
                    "format": entry.get("format"),
                    "optimizedUrls": entry.get("optimizedUrls"),
                    "thumbnailUrl": (entry.get("optimizedUrls") or {}).get("thumbnail"),
                    "cardUrl": (entry.get("optimizedUrls") or {}).get("card"),
                    "detailUrl": (entry.get("optimizedUrls") or {}).get("detail"),
                }
            ):
                summary["already_complete"].append(entry["productId"])
                continue
            if not entry.get("cloudinaryUrl") and not entry.get("publicId"):
                summary["failed"].append(entry["productId"])
                continue
            summary["incomplete"].append(entry["productId"])
            resource, ambiguous_ids = find_existing_asset(entry)
            if ambiguous_ids:
                summary["ambiguous"].append(f"{entry['productId']}: {', '.join(ambiguous_ids)}")
            if not resource:
                summary["missing"].append(entry["productId"])
                continue
            if dry_run:
                summary["repaired"].append(entry["productId"])
                continue
            apply_asset_to_manifest_entry(entry, resource, image_kind="product")
            summary["products_changed"] = True
            summary["repaired"].append(entry["productId"])
            continue

        if should_skip_entry(entry, overwrite=overwrite, sync_occasion_covers=sync_occasion_covers):
            summary["skipped"].append(entry["productId"])
            continue

        image_kind = "occasion" if is_gender_cover_entry(entry) or is_default_occasion_entry(entry) else "product"
        is_cover = image_kind == "occasion" and is_gender_cover_entry(entry)

        if manifest_entry_is_ready(entry) and not overwrite:
            if sync_occasion_covers and is_cover:
                summary["covers"]["already_linked"].append(entry["productId"])
            else:
                summary["skipped"].append(entry["productId"])
            continue

        file_path = local_image_for_entry(entry, image_index)
        if file_path is not None and entry.get("expectedFilename") != file_path.name:
            entry["expectedFilename"] = file_path.name

        if link_existing:
            resource = None
            ambiguous_ids: list[str] = []
            if debug_cover_lookup and is_cover:
                resource, ambiguous_ids, prefix, candidates = choose_existing_asset_from_candidates(entry)
                summary["cover_debug"].append(
                    {
                        "productId": entry["productId"],
                        "prefix": prefix,
                        "candidateCount": len(candidates),
                        "candidates": [resource_summary(resource) for resource in candidates[:10]],
                    }
                )
            else:
                resource, ambiguous_ids = find_existing_asset(entry)
            if ambiguous_ids:
                summary["ambiguous"].append(f"{entry['productId']}: {', '.join(ambiguous_ids)}")
                if is_cover:
                    summary["covers"]["ambiguous"].append(
                        f"{entry['productId']}: {', '.join(ambiguous_ids)}"
                    )
            if resource:
                if not dry_run:
                    apply_asset_to_manifest_entry(entry, resource, image_kind=image_kind)
                    if image_kind == "product":
                        summary["products_changed"] = True
                    else:
                        summary["occasions_changed"] = True
                summary["linked"].append(entry["productId"])
                summary["linked_public_ids"].append(resource["public_id"])
                if is_cover:
                    summary["covers"]["linked"].append(entry["productId"])
                continue
            expected = entry.get("expectedFilename") or entry["productId"]
            summary["missing"].append(expected)
            if is_cover:
                summary["covers"]["missing"].append(entry["productId"])
            summary["failed"].append(entry["productId"])
            if is_cover:
                summary["covers"]["failed"].append(entry["productId"])
            continue

        if file_path is None:
            expected = entry.get("expectedFilename") or entry["productId"]
            summary["missing"].append(expected)
            if is_cover:
                summary["covers"]["missing"].append(entry["productId"])
            elif link_existing:
                if not manifest_entry_is_ready(entry) or overwrite:
                    entry.setdefault("status", "missing")
            else:
                if not manifest_entry_is_ready(entry) or overwrite:
                    entry["cloudinaryUrl"] = ""
                    entry["status"] = "missing"
                    entry.pop("width", None)
                    entry.pop("height", None)
                    entry.pop("format", None)
                    entry.pop("optimizedUrls", None)
            continue

        summary["found"].append(f"{entry['productId']}:{file_path.name}")
        if link_existing:
            summary["skipped"].append(entry["productId"])
            continue
        if dry_run:
            print(f"dry-run upload-candidate {entry['productId']} {file_path.name} -> {entry['publicId']}")
            continue
        secure_url = upload_image(file_path, entry["publicId"])
        entry["cloudinaryUrl"] = secure_url
        entry["status"] = "ready"
        summary["uploaded"].append(entry["productId"])
        if image_kind == "product":
            summary["products_changed"] = True
        else:
            summary["occasions_changed"] = True

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync seed images to Cloudinary.")
    parser.add_argument("--dry-run", action="store_true", help="Report intended uploads only.")
    parser.add_argument(
        "--link-existing",
        action="store_true",
        help="Use existing Cloudinary assets at manifest public IDs without uploading local files.",
    )
    parser.add_argument(
        "--sync-mongodb",
        action="store_true",
        help="Update MongoDB image fields after JSON changes.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Re-upload or relink entries that are already ready in the manifest.",
    )
    parser.add_argument(
        "--repair-metadata",
        action="store_true",
        help="Backfill missing Cloudinary metadata and optimized URLs for existing assets without uploading.",
    )
    parser.add_argument(
        "--sync-occasion-covers",
        action="store_true",
        help="Link and persist the 12 existing gender-specific occasion covers without touching product data.",
    )
    parser.add_argument(
        "--debug-cover-lookup",
        action="store_true",
        help="Print candidate Cloudinary matches for the 12 gender-specific occasion covers.",
    )
    args = parser.parse_args()

    manifest = load_json(MANIFEST_PATH)
    ensure_gender_cover_entries(manifest)
    for entry in manifest:
        if entry.get("productId") == "prod-203":
            entry["expectedFilename"] = "prod-203-main.jpg"
        if entry.get("productId") == "prod-233":
            entry["expectedFilename"] = "prod-233-main.jpg"
    validate_manifest(manifest)

    image_index = build_local_image_index()
    local_cover_missing = verify_local_cover_files(image_index)
    if local_cover_missing:
        raise RuntimeError(
            f"Missing required local occasion covers: {', '.join(sorted(local_cover_missing))}"
        )

    if not args.dry_run or args.link_existing or args.repair_metadata:
        configure_cloudinary()

    summary = sync_manifest(
        manifest,
        dry_run=args.dry_run,
        link_existing=args.link_existing,
        overwrite=args.overwrite,
        repair_metadata=args.repair_metadata,
        sync_occasion_covers=args.sync_occasion_covers,
        debug_cover_lookup=args.debug_cover_lookup,
        image_index=image_index,
    )

    unmatched = report_unmatched_files(manifest, image_index)
    update_products = not args.sync_occasion_covers or summary["products_changed"]
    update_occasions = args.sync_occasion_covers or summary["occasions_changed"] or True
    products, occasions = update_seed_payloads(
        manifest,
        update_products=update_products,
        update_occasions=update_occasions,
    )
    if args.sync_occasion_covers and not args.dry_run:
        validate_synced_occasion_covers(occasions)

    if not args.dry_run:
        create_backups_once(MANIFEST_PATH, SEED_PRODUCTS_PATH, SEED_OCCASIONS_PATH)
        atomic_write_json(MANIFEST_PATH, manifest)
        if update_products:
            atomic_write_json(SEED_PRODUCTS_PATH, products)
        if update_occasions:
            atomic_write_json(SEED_OCCASIONS_PATH, occasions)
        if args.sync_mongodb:
            asyncio.run(
                sync_mongodb(
                    products,
                    occasions,
                    sync_products=update_products and not args.sync_occasion_covers,
                    sync_occasions=update_occasions,
                )
            )

    if args.repair_metadata:
        print("Cloudinary metadata repair complete")
        print(
            f"incomplete={len(summary['incomplete'])} repaired={len(summary['repaired'])} "
            f"already_complete={len(summary['already_complete'])} missing={len(summary['missing'])} "
            f"failed={len(summary['failed'])}"
        )
        if summary["repaired"]:
            print("repaired products:")
            for product_id in summary["repaired"]:
                print(f"- {product_id}")
        if summary["already_complete"]:
            print("already complete products:")
            for product_id in summary["already_complete"]:
                print(f"- {product_id}")
        if summary["missing"]:
            print("not found on cloudinary:")
            for product_id in summary["missing"]:
                print(f"- {product_id}")
        if summary["failed"]:
            print("failed products:")
            for product_id in summary["failed"]:
                print(f"- {product_id}")
        return

    print("Cloudinary image sync complete")
    print(
        f"uploaded={len(summary['uploaded'])} skipped={len(summary['skipped'])} "
        f"missing={len(summary['missing'])} linked={len(summary['linked'])} "
        f"found={len(summary['found'])} unmatched={len(unmatched)}"
    )
    print(
        f"covers linked={len(summary['covers']['linked'])} already_linked={len(summary['covers']['already_linked'])} "
        f"missing={len(summary['covers']['missing'])} ambiguous={len(summary['covers']['ambiguous'])} "
        f"failed={len(summary['covers']['failed'])}"
    )
    if summary["uploaded"]:
        print("uploaded products:")
        for product_id in summary["uploaded"]:
            print(f"- {product_id}")
    if summary["skipped"]:
        print("skipped entries:")
        for product_id in summary["skipped"]:
            print(f"- {product_id}")
    if summary["linked"]:
        print("linked existing cloudinary assets:")
        for product_id in summary["linked"]:
            print(f"- {product_id}")
    if summary["linked_public_ids"]:
        print("linked public ids:")
        for public_id in summary["linked_public_ids"]:
            print(f"- {public_id}")
    if summary["ambiguous"]:
        print("ambiguous cloudinary matches:")
        for item in summary["ambiguous"]:
            print(f"- {item}")
    if summary["found"]:
        print("found local image files:")
        for item in summary["found"]:
            print(f"- {item}")
    if summary["missing"]:
        print("missing images:")
        for filename in summary["missing"]:
            print(f"- {filename}")
    if summary["cover_debug"]:
        print("cover lookup diagnostics:")
        for item in summary["cover_debug"]:
            print(
                json.dumps(
                    {
                        "productId": item["productId"],
                        "prefix": item["prefix"],
                        "candidateCount": item["candidateCount"],
                        "candidates": item["candidates"],
                    },
                    indent=2,
                )
            )
    if unmatched:
        print("unmatched local files:")
        for filename in unmatched:
            print(f"- {filename}")


if __name__ == "__main__":
    main()
