"""Shopify product-JSON lookup shared by the scrape adapters.

Shopify stores serve the merchant's own product record at
/products/<handle>.json. Its `images` list is the product gallery in merchant
order, so the first entry is the product hero. Page <img> tags and og:image are
often logos, banners, ingredient tiles or cross-sells instead.

Its `vendor` is the merchant-declared brand, which beats guessing the brand from
the page title (titles often end in a color or variant, not the brand).

Best-effort and free: one plain GET, no API key. Any failure (non-Shopify
store, 404, bot wall, bad JSON) returns empty results.
"""

from __future__ import annotations

import json
import re
import subprocess
from urllib.parse import urlparse


def shopify_product_json_url(url: str) -> str | None:
    """Map a PDP URL (/products/<handle>, any prefix) to its /products/<handle>.json endpoint."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    m = re.search(r"/products/([^/?#]+?)(?:\.json)?/?$", parsed.path)
    if not m:
        return None
    return f"{parsed.scheme}://{parsed.netloc}/products/{m.group(1)}.json"


def parse_product_images(payload: object) -> list[str]:
    """Ordered, de-duplicated image URLs from a /products/<handle>.json payload."""
    product = payload.get("product") if isinstance(payload, dict) else None
    if not isinstance(product, dict):
        return []
    raw: list[object] = []
    images = product.get("images")
    if isinstance(images, list):
        raw.extend(images)
    if not raw and isinstance(product.get("image"), dict):
        raw.append(product["image"])
    out: list[str] = []
    for item in raw:
        src = str(item.get("src") or "").strip() if isinstance(item, dict) else ""
        if src.startswith("//"):
            src = "https:" + src
        if src and src not in out:
            out.append(src)
    return out


def _get(url: str, timeout_s: int = 15) -> str:
    result = subprocess.run(
        ["curl", "-sSfL", "--max-time", str(timeout_s), "-A", "brand-shoot-kit/0.1", url],
        check=True,
        capture_output=True,
    )
    return result.stdout.decode("utf-8", errors="ignore")


def parse_product_record(payload: object) -> dict:
    """Merchant facts from a /products/<handle>.json payload: vendor (the brand), title, type, tags."""
    product = payload.get("product") if isinstance(payload, dict) else None
    if not isinstance(product, dict):
        return {}
    tags = product.get("tags")
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    record = {
        "vendor": str(product.get("vendor") or "").strip(),
        "title": str(product.get("title") or "").strip(),
        "product_type": str(product.get("product_type") or "").strip(),
        "tags": [str(t) for t in tags] if isinstance(tags, list) else [],
    }
    return {k: v for k, v in record.items() if v}


def fetch_shopify_product(url: str) -> dict:
    """Best-effort {"images": [...], "record": {...}} for a Shopify PDP URL, from one GET.

    Empty images and record on any failure.
    """
    empty: dict = {"images": [], "record": {}}
    json_url = shopify_product_json_url(url)
    if not json_url:
        return empty
    try:
        payload = json.loads(_get(json_url))
    except Exception:
        return empty
    return {"images": parse_product_images(payload), "record": parse_product_record(payload)}


def fetch_shopify_product_images(url: str) -> list[str]:
    """Best-effort ordered product images for a Shopify PDP URL. [] on any failure."""
    return fetch_shopify_product(url)["images"]
