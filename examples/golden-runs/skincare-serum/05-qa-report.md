# QA Report

## Run Status
- Generation: Not Run (planning mode by default)
- Automated QA: Not Run

## Rubric
| Criterion | Weight | Score | Notes |
|---|---:|---:|---|
| Product accuracy | 30 | TBD | |
| Commerce usefulness | 20 | TBD | |
| Brand fit | 15 | TBD | |
| Scene realism | 15 | TBD | |
| Visual clarity | 10 | TBD | |
| AI artifact risk | 10 | TBD | |

## Automatic Rejection Triggers
- label text changed
- product geometry changed
- unreadable key text
- malformed hand interacting with product
- fake claims/certification
- product too small for commerce utility

## Automated QA Runs

### Run qa-20000101T000000Z
- Timestamp (UTC): 20000101T000000Z
- Mode: deterministic-manual
- Source manifest: `assets/generated/generation-manifest.json`
- Pass: 0 / 12
- Fail: 0
- Manual review required: 12

| Asset | Status | Score | Top Reasons |
|---|---|---:|---|
| shot-01 (Clean front label hero) | manual_review | 70.2 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-02 (Dropper label/detail angle) | manual_review | 66.9 | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-03 (Ingredient texture + supporting props) | manual_review | 70.7 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-04 (Sink routine product-in-use scene) | manual_review | 76.4 | dry-run placeholder asset requires manual visual review; weighted score below threshold |
| shot-05 (Morning hand-held scale proof) | manual_review | 70.65 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-06 (Bundle + contents layout) | manual_review | 77.15 | dry-run placeholder asset requires manual visual review; possible soft-focus or legibility issue |
| shot-07 (Human body-crop application in-use) | manual_review | 63.9 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-08 (Email routine hero) | manual_review | 73.55 | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-09 (Seasonal gift bundle) | manual_review | 74.15 | dry-run placeholder asset requires manual visual review; possible soft-focus or legibility issue |
| shot-10 (Marketplace white-ground) | manual_review | 73.8 | dry-run placeholder asset requires manual visual review; weighted score below threshold |
| shot-11 (Social benefit square) | manual_review | 74.4 | dry-run placeholder asset requires manual visual review; weighted score below threshold |
| shot-12 (Story routine vertical) | manual_review | 73.9 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |

## Reroll History

### Reroll Run reroll-20000101T000000Z
- Timestamp (UTC): 20000101T000000Z
- Mode: dry-run-simulated
- Eligible shots: 12
- Converged (live QA pass): 0
- Rerolled but unverified/simulated: 11
- Exhausted: 1

| Asset | Original Status | Attempts | Final Status | Reason |
|---|---|---:|---|---|
| shot-01 (Clean front label hero) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-02 (Dropper label/detail angle) | manual_review | 2 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-03 (Ingredient texture + supporting props) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-04 (Sink routine product-in-use scene) | manual_review | 2 | reroll_exhausted | dry-run placeholder asset requires manual visual review; weighted score below threshold |
| shot-05 (Morning hand-held scale proof) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-06 (Bundle + contents layout) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible soft-focus or legibility issue |
| shot-07 (Human body-crop application in-use) | manual_review | 2 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-08 (Email routine hero) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-09 (Seasonal gift bundle) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible soft-focus or legibility issue |
| shot-10 (Marketplace white-ground) | manual_review | 2 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; weighted score below threshold |
| shot-11 (Social benefit square) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; weighted score below threshold |
| shot-12 (Story routine vertical) | manual_review | 2 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
