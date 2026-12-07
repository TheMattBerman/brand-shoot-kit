#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

usage() {
  cat <<'USAGE'
Usage: ./scripts/run-live-proof.sh --url PRODUCT_URL --out OUTDIR [options]

Operator-safe one-product proof pipeline:
  scout/packet -> generate -> qa -> reroll (optional) -> export -> stealads handoff -> review-pack -> summary
  live generation auto-selects a safe reference image from scout evidence when available.

Required:
  --url PRODUCT_URL      Product URL to proof
  --out OUTDIR           Output packet directory

Safety controls:
  --dry-run              Force no-spend mode (default when --live-confirm is not set)
  --live-confirm         Explicitly permit live generation/vision calls (requires OPENAI_API_KEY)

Cost controls:
  --max-shots N          Max shots to generate for proof (default: 3)
  --reroll MODE          Reroll mode: off | dry | live (default: dry)

Image model:
  --tier TIER            standard (gpt-image-2.6-flare, default) | premium (gpt-image-2.6-sunburst, opt-in)
  --quality Q            auto | low | medium | high | xhigh | max (default: high)
  --reference-image SRC  Product reference image path or URL (default: auto-selected from scout)

Identity (when the page title or store data names the wrong brand/product):
  --brand NAME           Brand name override (prompts, docs, review page, StealAds handoff)
  --product NAME         Product name override

Other:
  --qa-threshold N       QA pass threshold 0-100 (default: 80)
  --scraper MODE         Scout scraper: auto | curl | firecrawl (default: auto)
                         auto follows env precedence: BSK_FORCE_SCRAPER then
                         FIRECRAWL_API_KEY; curl forces the no-key fallback.
  --help                 Show this help
USAGE
}

URL=""
OUT=""
MAX_SHOTS=3
QA_THRESHOLD=80
REROLL_MODE="dry"
TIER="standard"
QUALITY="high"
REFERENCE_IMAGE=""
BRAND=""
PRODUCT=""
DRY_RUN=false
LIVE_CONFIRM=false
SCRAPER="auto"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --url)
      URL="${2:-}"
      shift 2
      ;;
    --out)
      OUT="${2:-}"
      shift 2
      ;;
    --max-shots)
      MAX_SHOTS="${2:-}"
      shift 2
      ;;
    --qa-threshold)
      QA_THRESHOLD="${2:-}"
      shift 2
      ;;
    --reroll)
      REROLL_MODE="${2:-}"
      shift 2
      ;;
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    --live-confirm)
      LIVE_CONFIRM=true
      shift
      ;;
    --scraper)
      SCRAPER="${2:-}"
      shift 2
      ;;
    --tier)
      TIER="${2:-}"
      shift 2
      ;;
    --quality)
      QUALITY="${2:-}"
      shift 2
      ;;
    --reference-image)
      REFERENCE_IMAGE="${2:-}"
      shift 2
      ;;
    --brand)
      BRAND="${2:-}"
      shift 2
      ;;
    --product)
      PRODUCT="${2:-}"
      shift 2
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown argument: $1" >&2
      usage
      exit 1
      ;;
  esac
done

if [[ -z "$URL" || -z "$OUT" ]]; then
  echo "error: --url and --out are required" >&2
  usage
  exit 1
fi

if [[ "$DRY_RUN" == true && "$LIVE_CONFIRM" == true ]]; then
  echo "error: --dry-run and --live-confirm are mutually exclusive" >&2
  exit 1
fi

case "$REROLL_MODE" in
  off|dry|live) ;;
  *)
    echo "error: --reroll must be one of: off, dry, live" >&2
    exit 1
    ;;
esac

case "$SCRAPER" in
  auto|curl|firecrawl) ;;
  *)
    echo "error: --scraper must be one of: auto, curl, firecrawl" >&2
    exit 1
    ;;
esac

case "$TIER" in
  standard|premium) ;;
  *)
    echo "error: --tier must be one of: standard, premium" >&2
    exit 1
    ;;
esac

case "$QUALITY" in
  auto|low|medium|high|xhigh|max) ;;
  *)
    echo "error: --quality must be one of: auto, low, medium, high, xhigh, max" >&2
    exit 1
    ;;
esac

if ! [[ "$MAX_SHOTS" =~ ^[0-9]+$ ]] || [[ "$MAX_SHOTS" -lt 1 ]]; then
  echo "error: --max-shots must be a positive integer" >&2
  exit 1
fi

IDENTITY_ARGS=()
[[ -n "$BRAND" ]] && IDENTITY_ARGS+=(--brand "$BRAND")
[[ -n "$PRODUCT" ]] && IDENTITY_ARGS+=(--product "$PRODUCT")

MODE="dry-run"
if [[ "$LIVE_CONFIRM" == true ]]; then
  MODE="live"
fi
if [[ "$DRY_RUN" == true ]]; then
  MODE="dry-run"
fi

if [[ "$MODE" == "live" ]]; then
  if [[ -z "${OPENAI_API_KEY:-}" ]]; then
    echo "error: live mode requires OPENAI_API_KEY" >&2
    exit 1
  fi
fi

if [[ "$REROLL_MODE" == "live" && "$MODE" != "live" ]]; then
  echo "error: --reroll live requires --live-confirm" >&2
  exit 1
fi

OUT="$(mkdir -p "$OUT" && cd "$OUT" && pwd)"
RUN_LOG="$OUT/live-proof-commands.log"
SUMMARY="$OUT/LIVE_PROOF_SUMMARY.md"

COMMANDS=()

record_cmd() {
  local rendered=""
  local arg
  for arg in "$@"; do
    printf -v rendered '%s%q ' "$rendered" "$arg"
  done
  COMMANDS+=("${rendered% }")
}

run_cmd() {
  record_cmd "$@"
  "$@"
}

offline_scout_fixture() {
  local url="$1"
  local out_json="$2"
  python3 - "$url" "$out_json" <<'PY'
import json
import sys
from urllib.parse import urlparse

url = sys.argv[1]
out_json = sys.argv[2]

parsed = urlparse(url)
host = parsed.netloc or "example.com"
slug = parsed.path.strip("/") or "product"
name = slug.split("/")[-1].replace("-", " ").replace("_", " ").strip() or "Product"
name = " ".join(x.capitalize() for x in name.split())

payload = {
    "url": url,
    "title": f"{name} | {host}",
    "meta_description": "Offline dry-run scout fallback generated without network.",
    "og_title": f"{name}",
    "og_description": "Dry-run fallback content; replace with real scout evidence before broad rollout.",
    "h1": [name],
    "image_urls": [],
    "degraded_mode": True,
    "note": "offline_fallback_scout_generated_by_run-live-proof.sh",
}

with open(out_json, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2)
    f.write("\n")
PY
}

echo "[live-proof] mode=${MODE} url=${URL} out=${OUT} max_shots=${MAX_SHOTS} reroll=${REROLL_MODE}"

TMP_SCOUT=""
cleanup() {
  if [[ -n "$TMP_SCOUT" && -f "$TMP_SCOUT" ]]; then
    rm -f "$TMP_SCOUT"
  fi
}
trap cleanup EXIT

# 1) scout + packet
if [[ "$MODE" == "dry-run" ]]; then
  TMP_SCOUT="$(mktemp)"
  set +e
  run_cmd "$ROOT_DIR/scripts/scout-url.sh" --url "$URL" --out "$TMP_SCOUT"
  RC=$?
  set -e
  if [[ "$RC" -ne 0 ]]; then
    echo "[live-proof] scout-url fetch failed; using offline scout fallback for dry-run."
    offline_scout_fixture "$URL" "$TMP_SCOUT"
  fi
  run_cmd "$ROOT_DIR/scripts/run-brand-shoot.py" --scout-json "$TMP_SCOUT" --url "$URL" --out "$OUT" ${IDENTITY_ARGS[@]+"${IDENTITY_ARGS[@]}"}
else
  set +e
  run_cmd "$ROOT_DIR/scripts/run-brand-shoot.py" --url "$URL" --out "$OUT" --scraper "$SCRAPER" ${IDENTITY_ARGS[@]+"${IDENTITY_ARGS[@]}"}
  RC=$?
  set -e
  if [[ "$RC" -eq 2 ]]; then
    echo "[live-proof] scout failed (exit 2); recovery: re-run with --scraper curl" >&2
    exit 2
  elif [[ "$RC" -ne 0 ]]; then
    exit "$RC"
  fi
fi

# 2) generate
GEN_CMD=("$ROOT_DIR/scripts/generate-images.py" --packet "$OUT" --limit "$MAX_SHOTS")
if [[ "$MODE" == "live" ]]; then
  GEN_CMD+=(--live --auto-reference-image --tier "$TIER" --quality "$QUALITY")
  if [[ -n "$REFERENCE_IMAGE" ]]; then
    GEN_CMD+=(--reference-image "$REFERENCE_IMAGE")
  fi
fi
run_cmd "${GEN_CMD[@]}"

# 3) qa
QA_CMD=("$ROOT_DIR/scripts/qa-images.py" --packet "$OUT" --threshold "$QA_THRESHOLD")
if [[ "$MODE" == "live" ]]; then
  QA_CMD+=(--live)
fi
run_cmd "${QA_CMD[@]}"

# 4) reroll (optional)
if [[ "$REROLL_MODE" == "off" ]]; then
  echo "[live-proof] reroll stage skipped (--reroll off)"
else
  REROLL_CMD=("$ROOT_DIR/scripts/reroll-failed.py" --packet "$OUT")
  if [[ "$REROLL_MODE" == "live" ]]; then
    REROLL_CMD+=(--live --live-qa --qa-threshold "$QA_THRESHOLD" --tier "$TIER")
  fi
  run_cmd "${REROLL_CMD[@]}"
fi

# 5) export
run_cmd "$ROOT_DIR/scripts/export-packager.py" --packet "$OUT"

# 5b) StealAds handoff (local packaging only; no network, no spend)
run_cmd "$ROOT_DIR/scripts/stealads-handoff.py" --packet "$OUT"

# Write command log before the frontend is packaged so index.html can show provenance as present.
printf '%s\n' "${COMMANDS[@]}" > "$RUN_LOG"

# 6) review artifact packager (human JSON template + HTML contact sheet + magic frontend)
run_cmd "$ROOT_DIR/scripts/package-review-artifacts.py" --packet "$OUT"
printf '%s\n' "${COMMANDS[@]}" > "$RUN_LOG"

# 7) summary

python3 - "$OUT" "$SUMMARY" "$URL" "$MODE" "$MAX_SHOTS" "$QA_THRESHOLD" "$REROLL_MODE" "$RUN_LOG" <<'PY'
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

out = Path(sys.argv[1])
summary_path = Path(sys.argv[2])
url = sys.argv[3]
mode = sys.argv[4]
max_shots = int(sys.argv[5])
qa_threshold = float(sys.argv[6])
reroll_mode = sys.argv[7]
run_log = Path(sys.argv[8])

def load(path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))

man_gen = out / "assets" / "generated" / "generation-manifest.json"
man_qa = out / "assets" / "generated" / "qa-results.json"
man_reroll = out / "assets" / "generated" / "reroll-manifest.json"
man_review_pack = out / "assets" / "review" / "artifact-pack-manifest.json"
man_review_template = out / "assets" / "review" / "human-review-template.json"
man_contact_sheet = out / "assets" / "review" / "contact-sheet.html"
man_magic_index = out / "index.html"

export_manifests = sorted(out.glob("assets/exports/**/export-manifest.json"))
export_manifest = export_manifests[-1] if export_manifests else None

gen = load(man_gen) or {}
qa = load(man_qa) or {}
reroll = load(man_reroll) or {}
export = load(export_manifest) if export_manifest else {}
review_pack = load(man_review_pack) or {}

qa_summary = qa.get("summary", {})
reroll_summary = reroll.get("summary", {})
export_summary = export.get("summary", {})
review_summary = review_pack.get("summary", {})
decision_summary = (
    review_summary.get("suggested_decisions")
    or export_summary.get("decision_summary")
    or {"approve": 0, "reroll": 0, "reject": 0}
)

command_lines = run_log.read_text(encoding="utf-8").strip().splitlines() if run_log.exists() else []

def artifact_line(path):
    return f"- {'present' if path and Path(path).exists() else 'missing'}: `{path}`"

cost_block = [
    "- actual_cost_usd: unknown (not tracked by scripts yet)",
    f"- estimated_max_image_calls: <= {max_shots} + live reroll attempts (if enabled)",
    f"- estimated_max_vision_calls: <= {max_shots} when live QA is enabled",
]
if mode != "live":
    cost_block.append("- paid_calls_executed: 0 (dry-run mode)")

next_decisions = [
    "- Confirm product accuracy and label fidelity manually against source page/screenshots.",
    "- Review reroll reasons and decide threshold/rubric tuning before scaling.",
    "- Expand to 12 shots only after this proof is judged production-usable by human review.",
]

lines = [
    "# LIVE_PROOF_SUMMARY",
    "",
    "## Run Inputs",
    f"- timestamp_utc: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
    f"- mode: {mode}",
    f"- product_url: {url}",
    f"- out_dir: {out}",
    f"- max_shots: {max_shots}",
    f"- qa_threshold: {qa_threshold}",
    f"- reroll_mode: {reroll_mode}",
    "",
    "## Commands Run",
]

if command_lines:
    lines.extend([f"- `{c}`" for c in command_lines])
else:
    lines.append("- none recorded")

lines.extend(
    [
        "",
        "## Artifacts",
        artifact_line(man_gen),
        artifact_line(man_qa),
        artifact_line(man_reroll),
        artifact_line(export_manifest) if export_manifest else "- missing: export manifest",
        artifact_line(man_review_pack),
        artifact_line(man_review_template),
        artifact_line(man_magic_index),
        artifact_line(man_contact_sheet),
        "",
        "## Outcome Snapshot",
        f"- generated_entries: {len(gen.get('entries', []) or [])}",
        f"- qa_total: {qa_summary.get('total', 0)}",
        f"- qa_pass: {qa_summary.get('pass', 0)}",
        f"- qa_fail: {qa_summary.get('fail', 0)}",
        f"- qa_manual_review: {qa_summary.get('manual_review', 0)}",
        f"- reroll_eligible_shots: {reroll_summary.get('eligible_shots', 0)}",
        f"- reroll_pass_after_reroll: {reroll_summary.get('pass_after_reroll', 0)}",
        f"- reroll_exhausted: {reroll_summary.get('reroll_exhausted', 0)}",
        f"- export_packaged_assets: {export_summary.get('packaged_assets', 0)}",
        f"- export_copied_files: {export_summary.get('copied_files', 0)}",
        f"- suggested_approve: {decision_summary.get('approve', 0)}",
        f"- suggested_reroll: {decision_summary.get('reroll', 0)}",
        f"- suggested_reject: {decision_summary.get('reject', 0)}",
        f"- magic_frontend: {man_magic_index}",
        "",
        "## Cost Tracking",
    ]
)
lines.extend(cost_block)

lines.extend(
    [
        "",
        "## Next Decisions",
    ]
)
lines.extend(next_decisions)
lines.append("")

summary_path.write_text("\n".join(lines), encoding="utf-8")
print(summary_path)
PY

echo "[live-proof] summary: $SUMMARY"
