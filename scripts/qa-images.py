#!/usr/bin/env python3
"""QA scoring for generated Brand Shoot assets.

Two modes:

- `--live`: a vision model looks at the generated image *side by side with the
  real product reference image* and the preservation brief, and judges product
  fidelity against the reference, not just the prompt. This is the only mode
  that can mark a real image `pass`.
- default (`deterministic-manual`): simulated, hash-derived scores that exist to
  exercise the reroll/export/review flow in evals and dry runs. It never looks
  at pixels, so it can never approve a real image; anything that isn't a dry-run
  placeholder is routed to `manual_review`.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

UTC = timezone.utc
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from packet_utils import dump_json, ensure_packet_dir, load_json

DEFAULT_VISION_MODEL = "gpt-5.6"
# Product truth gate: a shot that fails fidelity to the reference fails QA no
# matter how pretty the weighted score is.
PRODUCT_ACCURACY_FLOOR = 85

CRITERIA: List[Tuple[str, int]] = [
    ("product_accuracy", 30),
    ("commerce_usefulness", 20),
    ("brand_fit", 15),
    ("scene_realism", 15),
    ("visual_clarity", 10),
    ("artifact_risk", 10),
]


class OpenAIVisionProvider:
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def score(
        self,
        image_path: Path,
        shot: Dict[str, Any],
        reference_path: Optional[Path] = None,
        preservation_rules: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        def data_url(path: Path) -> str:
            mime = mimetypes.guess_type(path.name)[0] or "image/png"
            return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"

        rules = "\n".join(f"- {r}" for r in (preservation_rules or [])[:20]) or "- (no preservation brief found)"
        if reference_path is not None:
            fidelity_task = (
                "IMAGE 1 is the REAL product reference. IMAGE 2 is the AI-generated candidate. "
                "Score product_accuracy by comparing IMAGE 2 against IMAGE 1: package shape and proportions, "
                "label text and logo (spelling, placement, hierarchy), colors and finishes, cap/closure, "
                "product count and variant. Any changed, invented, or illegible label text, wrong variant, "
                "or wrong count is a reject reason and product_accuracy must be below 70."
            )
        else:
            fidelity_task = (
                "No reference image is available, so product fidelity cannot be verified. "
                "Score product_accuracy no higher than 60 and add the reject reason "
                "'no reference image: product fidelity unverified'."
            )
        prompt = (
            "You are the QA gate for an ecommerce product photo shoot. Product truth beats aesthetics.\n"
            f"{fidelity_task}\n"
            f"Shot: {shot.get('shot_name')} | Ratio: {shot.get('ratio')} | Use case: {shot.get('use_case')}\n"
            f"Prompt intent: {shot.get('prompt')}\n"
            f"Negative constraints: {', '.join(shot.get('negative_constraints', []))}\n"
            f"Must-preserve rules:\n{rules}\n"
            "Also reject for: fake badges/claims/certifications, malformed hands touching product, "
            "product too small or obscured for commerce use, extra unwanted products.\n"
            "Scores are 0-100 integers. artifact_risk: 100 means NO visible artifacts."
        )

        content: List[Dict[str, Any]] = [{"type": "input_text", "text": prompt}]
        if reference_path is not None:
            content.append({"type": "input_text", "text": "IMAGE 1 (real product reference):"})
            content.append({"type": "input_image", "image_url": data_url(reference_path)})
            content.append({"type": "input_text", "text": "IMAGE 2 (generated candidate):"})
        content.append({"type": "input_image", "image_url": data_url(image_path)})

        score_props = {key: {"type": "integer"} for key, _ in CRITERIA}
        payload = {
            "model": self.model,
            "input": [{"role": "user", "content": content}],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "brand_shoot_qa",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "additionalProperties": False,
                        "required": ["scores", "reject_reasons", "pass", "summary"],
                        "properties": {
                            "scores": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": [key for key, _ in CRITERIA],
                                "properties": score_props,
                            },
                            "reject_reasons": {"type": "array", "items": {"type": "string"}},
                            "pass": {"type": "boolean"},
                            "summary": {"type": "string"},
                        },
                    },
                }
            },
        }

        req = urllib.request.Request(
            "https://api.openai.com/v1/responses",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"OpenAI vision scoring failed ({exc.code}): {details}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"OpenAI vision request failed: {exc}") from exc

        text = _extract_output_text(body)
        if not text:
            raise RuntimeError(f"OpenAI response missing output text: {body}")

        try:
            parsed = parse_json_object(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Could not parse OpenAI vision JSON: {text}") from exc

        return parsed


def parse_json_object(text: str) -> Dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise
        payload = json.loads(cleaned[start : end + 1])
    if not isinstance(payload, dict):
        raise json.JSONDecodeError("expected JSON object", cleaned, 0)
    return payload


def _extract_output_text(body: Dict[str, Any]) -> str:
    if isinstance(body.get("output_text"), str) and body["output_text"].strip():
        return body["output_text"].strip()

    output = body.get("output") or []
    chunks = []
    for item in output:
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                chunks.append(content.get("text", ""))
    return "\n".join(c for c in chunks if c).strip()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run QA scoring on generated packet assets")
    p.add_argument("--packet", required=True, help="Path to packet directory")
    p.add_argument("--manifest", help="Path to generation manifest (default: latest in assets/generated)")
    p.add_argument("--out", help="QA JSON output path (default: <packet>/assets/generated/qa-results.json)")
    p.add_argument("--live", action="store_true", help="Use OpenAI vision scoring")
    p.add_argument("--model", default=DEFAULT_VISION_MODEL, help="OpenAI vision model for live mode")
    p.add_argument("--threshold", type=float, default=80.0, help="Pass threshold (0-100)")
    return p.parse_args()


def resolve_manifest(packet_dir: Path, override: str) -> Path:
    if override:
        path = Path(override).resolve()
        if not path.exists():
            raise SystemExit(f"error: manifest not found: {path}")
        return path

    candidate = packet_dir / "assets" / "generated" / "generation-manifest.json"
    if candidate.exists():
        return candidate

    raise SystemExit("error: generation manifest not found; run generate-images.py first")


def deterministic_scores(entry: Dict[str, Any]) -> Dict[str, int]:
    # Dry-run placeholders: leave the PNG hash out so simulated scores don't
    # change with the zlib build that compressed the placeholder.
    image_hash = "" if entry.get("dry_run", False) else entry.get("image_sha256", "")
    seed_text = f"{entry.get('asset_id')}|{entry.get('shot_name')}|{entry.get('prompt')}|{image_hash}"
    digest = hashlib.sha256(seed_text.encode("utf-8")).hexdigest()
    nums = [int(digest[i : i + 2], 16) for i in range(0, 24, 2)]

    out: Dict[str, int] = {}
    for i, (key, _weight) in enumerate(CRITERIA):
        base = 62 + (nums[i] % 33)  # 62..94
        if entry.get("dry_run", False):
            base -= 6
        out[key] = max(0, min(100, base))
    return out


def weighted_score(scores: Dict[str, int]) -> float:
    total = 0.0
    for key, weight in CRITERIA:
        total += scores.get(key, 0) * (weight / 100.0)
    return round(total, 2)


def derive_reject_reasons(entry: Dict[str, Any], scores: Dict[str, int], threshold: float) -> List[str]:
    reasons: List[str] = []
    if entry.get("dry_run", False):
        reasons.append("dry-run placeholder asset requires manual visual review")
    if scores.get("product_accuracy", 0) < 74:
        reasons.append("possible label/geometry mismatch risk")
    if scores.get("commerce_usefulness", 0) < 72:
        reasons.append("product framing may be too weak for commerce")
    if scores.get("visual_clarity", 0) < 70:
        reasons.append("possible soft-focus or legibility issue")
    if weighted_score(scores) < threshold:
        reasons.append("weighted score below threshold")

    # deterministic occasional failure reason to exercise reroll flow
    digest = hashlib.sha256((entry.get("asset_id", "") + entry.get("shot_name", "")).encode("utf-8")).hexdigest()
    if int(digest[:2], 16) % 11 == 0:
        reasons.append("simulated artifact risk trigger for smoke/eval coverage")

    seen = set()
    deduped = []
    for r in reasons:
        if r not in seen:
            seen.add(r)
            deduped.append(r)
    return deduped


def update_qa_markdown(report_path: Path, qa_payload: Dict[str, Any]) -> None:
    existing = report_path.read_text(encoding="utf-8") if report_path.exists() else "# QA Report\n"
    section_header = "## Automated QA Runs"
    if section_header not in existing:
        existing = existing.rstrip() + "\n\n" + section_header + "\n"

    run = qa_payload["run"]
    summary = qa_payload["summary"]
    lines = [
        f"### Run {run['run_id']}",
        f"- Timestamp (UTC): {run['timestamp_utc']}",
        f"- Mode: {run['mode']}",
        f"- Source manifest: `{run['manifest_path']}`",
        f"- Pass: {summary['pass']} / {summary['total']}",
        f"- Fail: {summary['fail']}",
        f"- Manual review required: {summary['manual_review']}",
        "",
        "| Asset | Status | Score | Top Reasons |",
        "|---|---|---:|---|",
    ]

    for item in qa_payload["results"]:
        reasons = "; ".join(item.get("reject_reasons", [])[:2]) or "none"
        lines.append(f"| {item['asset_id']} ({item['shot_name']}) | {item['status']} | {item['weighted_score']} | {reasons} |")

    block = "\n".join(lines) + "\n"
    report_path.write_text(existing.rstrip() + "\n\n" + block, encoding="utf-8")


def normalize_live_response(resp: Dict[str, Any], entry: Dict[str, Any], threshold: float) -> Dict[str, Any]:
    scores_in = resp.get("scores") or {}
    scores = {key: int(scores_in.get(key, 0)) for key, _ in CRITERIA}
    score = weighted_score(scores)
    reject_reasons = [str(r) for r in (resp.get("reject_reasons") or [])]
    if scores["product_accuracy"] < PRODUCT_ACCURACY_FLOOR:
        reject_reasons.append(f"product_accuracy {scores['product_accuracy']} below floor {PRODUCT_ACCURACY_FLOOR}")
    passed = bool(resp.get("pass", False)) and score >= threshold and not reject_reasons

    return {
        "asset_id": entry.get("asset_id"),
        "shot_name": entry.get("shot_name"),
        "image_path": entry.get("image_path"),
        "scores": scores,
        "weighted_score": score,
        "status": "pass" if passed else "fail",
        "reject_reasons": reject_reasons,
        "reroll_instruction": entry.get("reroll_if_failed", ""),
        "summary": str(resp.get("summary", "")),
        "reference_compared": bool(entry.get("_reference_compared")),
    }


def load_preservation_rules(packet_dir: Path) -> List[str]:
    path = packet_dir / "preservation.json"
    if not path.exists():
        return []
    try:
        data = load_json(path)
    except Exception:
        return []
    rules: List[str] = []
    for key in ("must_preserve", "never_change", "distortion_risks"):
        value = data.get(key)
        if isinstance(value, list):
            rules.extend(str(v) for v in value if v)
        elif isinstance(value, str) and value:
            rules.append(value)
    return rules


def entry_reference(entry: Dict[str, Any], manifest: Dict[str, Any]) -> Optional[Path]:
    raw = entry.get("reference_image_path") or manifest.get("reference_image_path")
    if not raw:
        return None
    path = Path(str(raw))
    return path if path.exists() else None


def main() -> int:
    args = parse_args()
    packet_dir = Path(args.packet).resolve()
    ensure_packet_dir(packet_dir)

    manifest_path = resolve_manifest(packet_dir, args.manifest)
    manifest = load_json(manifest_path)
    entries = manifest.get("entries") or []
    if not entries:
        print("error: generation manifest has no entries", file=sys.stderr)
        return 2

    qa_out = Path(args.out).resolve() if args.out else packet_dir / "assets" / "generated" / "qa-results.json"

    mode = "deterministic-manual"
    vision = None
    if args.live:
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            print("error: --live set but OPENAI_API_KEY missing", file=sys.stderr)
            return 2
        mode = "live-openai-vision"
        vision = OpenAIVisionProvider(key, args.model)

    preservation_rules = load_preservation_rules(packet_dir)
    results: List[Dict[str, Any]] = []
    for entry in entries:
        image_path = Path(entry.get("image_path", ""))
        if entry.get("status") in {"error", "awaiting_agent_generation"} or not image_path.exists():
            if entry.get("status") == "error":
                reason = f"generation error: {entry.get('error', 'unknown')}"
            elif entry.get("status") == "awaiting_agent_generation":
                reason = "awaiting agent generation"
            else:
                reason = "missing generated image file"
            results.append(
                {
                    "asset_id": entry.get("asset_id"),
                    "shot_name": entry.get("shot_name"),
                    "image_path": str(image_path),
                    "scores": {k: 0 for k, _ in CRITERIA},
                    "weighted_score": 0,
                    "status": "fail",
                    "reject_reasons": [reason],
                    "reroll_instruction": entry.get("reroll_if_failed", ""),
                }
            )
            continue

        if vision is not None:
            try:
                reference_path = entry_reference(entry, manifest)
                live_resp = vision.score(image_path, entry, reference_path, preservation_rules)
                item = normalize_live_response(
                    live_resp, {**entry, "_reference_compared": reference_path is not None}, args.threshold
                )
                results.append(item)
                continue
            except Exception as exc:  # pragma: no cover - live path
                results.append(
                    {
                        "asset_id": entry.get("asset_id"),
                        "shot_name": entry.get("shot_name"),
                        "image_path": str(image_path),
                        "scores": {k: 0 for k, _ in CRITERIA},
                        "weighted_score": 0,
                        "status": "fail",
                        "reject_reasons": [f"live vision error: {exc}"],
                        "reroll_instruction": entry.get("reroll_if_failed", ""),
                    }
                )
                continue

        scores = deterministic_scores(entry)
        score = weighted_score(scores)
        reject_reasons = derive_reject_reasons(entry, scores, args.threshold)
        if entry.get("dry_run", False):
            status = "manual_review"
        else:
            # Simulated scores never looked at this real image: it cannot pass here.
            status = "manual_review"
            reject_reasons = [
                "unverified: simulated scoring cannot see the image; re-run QA with --live or review by eye"
            ] + [r for r in reject_reasons if "simulated" not in r]

        results.append(
            {
                "asset_id": entry.get("asset_id"),
                "shot_name": entry.get("shot_name"),
                "image_path": str(image_path),
                "scores": scores,
                "weighted_score": score,
                "status": status,
                "reject_reasons": reject_reasons,
                "reroll_instruction": entry.get("reroll_if_failed", ""),
                "scores_simulated": True,
            }
        )

    summary = {
        "total": len(results),
        "pass": sum(1 for r in results if r["status"] == "pass"),
        "fail": sum(1 for r in results if r["status"] == "fail"),
        "manual_review": sum(1 for r in results if r["status"] == "manual_review"),
    }
    reroll_queue = [
        {
            "asset_id": r["asset_id"],
            "shot_name": r["shot_name"],
            "reasons": r.get("reject_reasons", []),
            "reroll_instruction": r.get("reroll_instruction", ""),
        }
        for r in results
        if r["status"] in {"fail", "manual_review"}
    ]

    run_stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    payload = {
        "run": {
            "run_id": f"qa-{run_stamp}",
            "timestamp_utc": run_stamp,
            "mode": mode,
            "manifest_path": str(manifest_path),
            "packet_dir": str(packet_dir),
            "threshold": args.threshold,
            "model": args.model if vision is not None else "none",
        },
        "summary": summary,
        "reroll_queue": reroll_queue,
        "results": results,
    }

    dump_json(qa_out, payload)
    update_qa_markdown(packet_dir / "05-qa-report.md", payload)
    print(str(qa_out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
