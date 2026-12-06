# stealads-handoff contract

Input:
- `assets/generated/generation-manifest.json`
- `assets/generated/qa-results.json` (only `pass` from live, reference-compared QA is eligible by default)
- `scout.json` (brand, product, claims)

Output artifacts:
- `stealads/stealads-handoff.json` (schema `brand-shoot-kit/stealads-handoff@1`)
- `stealads/upload/*`: copies of at most 512 KiB, ready for `upload_brand_asset` (the connector's inline-upload cap; `register_brand_asset_url` imports up to 10 MiB by URL and is preferred when `--public-base-url` is set)
- `stealads/stealads-results.json`: written by the agent after StealAds calls

Required asset fields:
- `asset_id`, `shot_name`, `asset_type` (product | lifestyle | model), `ratio`, `upload_path`, `upload_ready`, `idempotency_key`, `qa_verified`, `description`, `tags`

Rules:
- The script makes no network calls and spends nothing. StealAds calls happen only in the agent, through the StealAds connector.
- `campaign_handoff.offer` is always null. Offers come from the user.

Executable owner:
- `scripts/stealads-handoff.py`
- Agent side: `skills/stealads-handoff/SKILL.md`
