#!/usr/bin/env python3
"""Prepare a StealAds handoff from a finished Brand Shoot packet.

Brand Shoot Kit doesn't make ads. It produces product images QA has checked
against the real product reference. This stage packages those approved shots so
an agent with the StealAds connector can:

  1. upload them as StealAds brand assets (product / lifestyle / model images),
     optionally making the best one the brand's primary product image, and
  2. start a StealAds image campaign that features that product image.

No network calls and no spend happen here. StealAds' asset and campaign tools
need the user's own sign-in, so the agent runs them through the StealAds
connector (see skills/stealads-handoff/SKILL.md), which previews every
credit-spending call before asking for approval.

Writes:
  <packet>/stealads/stealads-handoff.json
  <packet>/stealads/upload/*            (upload-ready copies, when they can be made)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from packet_utils import dump_json, ensure_packet_dir, load_json, slug

try:  # pragma: no cover - optional dependency
    from PIL import Image
except Exception:  # pragma: no cover - optional dependency
    Image = None  # type: ignore

UTC = timezone.utc
STEALADS_URL = "https://stealads.ai"
# Limits of the StealAds connector's two image tools (not of StealAds itself):
# upload_brand_asset takes base64 inside the tool call, capped at 512 KiB of
# decoded bytes; register_brand_asset_url imports from a public HTTPS URL, up to
# 10 MiB. Full-resolution shots should go by URL when the packet is hosted.
UPLOAD_MAX_BYTES = 512 * 1024
URL_IMPORT_MAX_BYTES = 10 * 1024 * 1024
CAMPAIGN_SIZES = ["1:1", "4:5", "9:16", "16:9"]

PRODUCT_HINTS = ("pdp", "hero", "marketplace", "amazon", "white", "label", "detail", "front", "packshot")
MODEL_HINTS = ("model", "hand", "held", "human", "body", "application", "in-use", "wearing")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Package QA-approved shots for StealAds (no network, no spend)")
    p.add_argument("--packet", required=True, help="Packet directory")
    p.add_argument("--max-assets", type=int, default=6, help="Max shots to hand off (default: 6)")
    p.add_argument(
        "--include-unverified",
        action="store_true",
        help="Also hand off real (non-placeholder) shots in manual_review, marked qa_verified=false",
    )
    p.add_argument(
        "--public-base-url",
        help="HTTPS URL where this packet directory is hosted; enables register_brand_asset_url for large files",
    )
    p.add_argument("--brand-id", help="StealAds brand id, if already known (otherwise the agent asks)")
    return p.parse_args()


def asset_type_for(entry: Dict[str, Any]) -> str:
    text = " ".join(
        str(entry.get(k) or "") for k in ("use_case", "channel", "shot_name")
    ).lower()
    if any(h in text for h in MODEL_HINTS):
        return "model"
    if any(h in text for h in PRODUCT_HINTS):
        return "product"
    return "lifestyle"


def make_upload_copy(source: Path, dest_dir: Path, stem: str) -> Dict[str, Any]:
    """Return upload info: a <=512 KiB file for upload_brand_asset when possible."""
    size = source.stat().st_size
    suffix = source.suffix.lower()
    content_type = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(
        suffix, "image/png"
    )
    if size <= UPLOAD_MAX_BYTES:
        dest = dest_dir / f"{stem}{suffix}"
        shutil.copy2(source, dest)
        return {"upload_path": dest, "content_type": content_type, "upload_bytes": size, "upload_ready": True}

    if Image is not None:  # pragma: no cover - optional dependency
        with Image.open(source) as img:
            rgb = img.convert("RGB")
            for max_edge in (2048, 1600, 1280, 1024):
                candidate = rgb.copy()
                candidate.thumbnail((max_edge, max_edge))
                for quality in (90, 85, 80, 72):
                    buf = io.BytesIO()
                    candidate.save(buf, format="JPEG", quality=quality, optimize=True)
                    if buf.tell() <= UPLOAD_MAX_BYTES:
                        dest = dest_dir / f"{stem}.jpg"
                        dest.write_bytes(buf.getvalue())
                        return {
                            "upload_path": dest,
                            "content_type": "image/jpeg",
                            "upload_bytes": buf.tell(),
                            "upload_ready": True,
                            "upload_note": f"jpeg q{quality}, max edge {max_edge}px",
                        }

    return {
        "upload_path": None,
        "content_type": content_type,
        "upload_bytes": size,
        "upload_ready": False,
        "upload_note": (
            f"{size} bytes is over the 512 KiB upload limit and Pillow is unavailable. Either host the packet "
            "(--public-base-url) and use register_brand_asset_url, or convert to a JPEG under 512 KiB first "
            "(e.g. `magick IN.png -resize '2048x2048>' -quality 85 OUT.jpg`)."
        ),
    }


def prompt_draft(scout: Dict[str, Any]) -> str:
    brand = str(scout.get("brand_name") or "").strip()
    product = str(scout.get("product_name") or scout.get("title") or "the product").strip()
    claims = [str(c).strip() for c in (scout.get("claims_benefits") or []) if str(c).strip()][:2]
    parts = [
        f"Feature {product}" + (f" from {brand}" if brand and brand.lower() not in product.lower() else "") + ".",
        "Use the selected product image exactly as shown: do not change the packaging, label text, colors or product count.",
    ]
    if claims:
        parts.append("Product page claims (only use these, verbatim): " + " | ".join(c[:160] for c in claims))
    return " ".join(parts)


def main() -> int:
    args = parse_args()
    packet = Path(args.packet).resolve()
    ensure_packet_dir(packet)
    gen_path = packet / "assets" / "generated" / "generation-manifest.json"
    qa_path = packet / "assets" / "generated" / "qa-results.json"
    for path in (gen_path, qa_path):
        if not path.exists():
            print(f"error: required file not found: {path}", file=sys.stderr)
            return 2

    generation = load_json(gen_path)
    qa = load_json(qa_path)
    scout = load_json(packet / "scout.json") if (packet / "scout.json").exists() else {}
    qa_mode = str((qa.get("run") or {}).get("mode") or "unknown")
    qa_by_asset = {str(r.get("asset_id")): r for r in qa.get("results", [])}

    out_dir = packet / "stealads"
    upload_dir = out_dir / "upload"
    if upload_dir.exists():
        shutil.rmtree(upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    candidates: List[Dict[str, Any]] = []
    skipped: List[Dict[str, str]] = []
    for entry in generation.get("entries", []):
        asset_id = str(entry.get("asset_id"))
        result = qa_by_asset.get(asset_id, {})
        status = str(result.get("status") or "unscored")
        image_path = Path(str(entry.get("image_path") or ""))
        if entry.get("dry_run") or entry.get("status") != "generated" or not image_path.exists():
            skipped.append({"asset_id": asset_id, "reason": "no real generated image (dry-run placeholder, error or missing)"})
            continue
        verified = status == "pass" and qa_mode.startswith("live")
        if not verified and not (args.include_unverified and status == "manual_review"):
            skipped.append({"asset_id": asset_id, "reason": f"QA status {status} ({qa_mode}); only live-QA passes are handed off"})
            continue
        candidates.append({"entry": entry, "qa": result, "verified": verified})

    def rank(c: Dict[str, Any]) -> tuple:
        scores = c["qa"].get("scores") or {}
        return (
            0 if c["verified"] else 1,
            0 if asset_type_for(c["entry"]) == "product" else 1,
            -float(scores.get("product_accuracy") or 0),
            -float(c["qa"].get("weighted_score") or 0),
        )

    candidates.sort(key=rank)
    for c in candidates[args.max_assets :]:
        skipped.append({"asset_id": str(c["entry"].get("asset_id")), "reason": f"over --max-assets {args.max_assets}"})
    candidates = candidates[: max(0, args.max_assets)]

    base_url = (args.public_base_url or "").rstrip("/")
    if base_url and not base_url.startswith("https://"):
        print("error: --public-base-url must be https://", file=sys.stderr)
        return 2

    assets: List[Dict[str, Any]] = []
    for c in candidates:
        entry, result = c["entry"], c["qa"]
        source = Path(str(entry["image_path"]))
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        stem = f"{entry.get('asset_id')}--{slug(str(entry.get('shot_name') or ''))}"
        upload = make_upload_copy(source, upload_dir, stem)
        rel_source = source.relative_to(packet).as_posix() if source.is_relative_to(packet) else None
        scores = result.get("scores") or {}
        ratio = str(entry.get("requested_ratio") or entry.get("ratio") or "1:1")
        assets.append(
            {
                "asset_id": entry.get("asset_id"),
                "shot_name": entry.get("shot_name"),
                "asset_type": asset_type_for(entry),
                "ratio": ratio,
                "source_path": rel_source or str(source),
                "upload_path": upload["upload_path"].relative_to(packet).as_posix() if upload["upload_path"] else None,
                "upload_content_type": upload["content_type"],
                "upload_bytes": upload["upload_bytes"],
                "upload_ready": upload["upload_ready"],
                "upload_note": upload.get("upload_note"),
                "public_url": (
                    f"{base_url}/{rel_source}"
                    if base_url and rel_source and source.stat().st_size <= URL_IMPORT_MAX_BYTES
                    else None
                ),
                "idempotency_key": f"bsk-{digest[:32]}",
                "image_sha256": digest,
                "qa_verified": c["verified"],
                "qa_status": result.get("status"),
                "product_accuracy": scores.get("product_accuracy"),
                "weighted_score": result.get("weighted_score"),
                "reference_compared": bool(result.get("reference_compared")),
                "description": (
                    f"{entry.get('shot_name')} ({ratio}). Brand Shoot Kit shot of "
                    f"{scout.get('product_name') or 'the product'}; "
                    + (
                        f"QA product accuracy {scores.get('product_accuracy')}/100 against the real product reference."
                        if c["verified"]
                        else "NOT verified by live QA; review by eye before using."
                    )
                )[:2000],
                "tags": [t for t in ["brand-shoot-kit", slug(str(entry.get("use_case") or "")), ratio.replace(":", "x"), "qa-pass" if c["verified"] else "qa-unverified"] if t][:20],
            }
        )

    product_assets = [a for a in assets if a["asset_type"] == "product" and a["qa_verified"]]
    primary = product_assets[0]["asset_id"] if product_assets else None
    ratios_present = sorted({a["ratio"] for a in assets if a["ratio"] in CAMPAIGN_SIZES}, key=CAMPAIGN_SIZES.index)

    payload: Dict[str, Any] = {
        "schema": "brand-shoot-kit/stealads-handoff@1",
        "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "ready" if assets else "no_eligible_assets",
        "stealads_url": STEALADS_URL,
        "packet_dir": str(packet),
        "qa_mode": qa_mode,
        "brand": {
            "name": scout.get("brand_name"),
            "product_name": scout.get("product_name"),
            "product_url": scout.get("url"),
            "stealads_brand_id": args.brand_id,
        },
        "assets": assets,
        "skipped": skipped,
        # 1) Brand assets: every approved shot becomes a StealAds brand image.
        "brand_asset_handoff": {
            "tools": [
                "register_brand_asset_url (public_url: full resolution, up to 10 MiB; preferred)",
                "upload_brand_asset (upload_path: copy of at most 512 KiB, the connector's inline-upload cap)",
            ],
            "primary_product_candidate": primary,
            "set_primary_requires_user_ok": True,
        },
        # 2) Campaign: StealAds makes ads featuring the approved product image.
        "campaign_handoff": {
            "tool": "create_campaign",
            "product_image_from_asset": primary,
            "suggested_size": ratios_present[0] if ratios_present else "1:1",
            "available_sizes": ratios_present or ["1:1"],
            "prompt_draft": prompt_draft(scout),
            "offer": None,
            "rules": [
                "Always run the cost preview first and get explicit user approval before confirm:true.",
                "Offers and prices come only from the user or saved StealAds brand info; never invent them.",
            ],
        },
        "results_path": "stealads/stealads-results.json",
    }
    if not assets:
        payload["next_step"] = (
            "No live-QA-approved shots yet. Run a live proof (run-live-proof.sh --live-confirm), "
            "or pass --include-unverified after reviewing images by eye."
        )

    out_path = out_dir / "stealads-handoff.json"
    dump_json(out_path, payload)
    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
