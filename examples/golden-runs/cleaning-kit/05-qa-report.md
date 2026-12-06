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
| shot-01 (Clean front kit hero) | manual_review | 73.8 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-02 (Label/detail trigger-spray angle) | manual_review | 72.55 | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-03 (Cleaning tools + supporting props) | manual_review | 77.35 | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-04 (Kitchen counter product-in-use wipe scene) | manual_review | 73.15 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-05 (Hand-held spray scale proof) | manual_review | 73.1 | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-06 (Bundle + refill contents layout) | manual_review | 68.65 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-07 (Human body-crop wipe in-use) | manual_review | 70.7 | dry-run placeholder asset requires manual visual review; possible soft-focus or legibility issue |
| shot-08 (Email reset-clean hero) | manual_review | 72.3 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-09 (Seasonal spring-clean gifting) | manual_review | 66.65 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-10 (Marketplace white-ground) | manual_review | 70.7 | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-11 (Social clean-benefit square) | manual_review | 70.85 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-12 (Story clean-routine vertical) | manual_review | 68.85 | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |

## Reroll History

### Reroll Run reroll-20000101T000000Z
- Timestamp (UTC): 20000101T000000Z
- Mode: dry-run-simulated
- Eligible shots: 12
- Converged (live QA pass): 0
- Rerolled but unverified/simulated: 12
- Exhausted: 0

| Asset | Original Status | Attempts | Final Status | Reason |
|---|---|---:|---|---|
| shot-01 (Clean front kit hero) | manual_review | 2 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-02 (Label/detail trigger-spray angle) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-03 (Cleaning tools + supporting props) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-04 (Kitchen counter product-in-use wipe scene) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-05 (Hand-held spray scale proof) | manual_review | 2 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-06 (Bundle + refill contents layout) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-07 (Human body-crop wipe in-use) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible soft-focus or legibility issue |
| shot-08 (Email reset-clean hero) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-09 (Seasonal spring-clean gifting) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-10 (Marketplace white-ground) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; product framing may be too weak for commerce |
| shot-11 (Social clean-benefit square) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
| shot-12 (Story clean-routine vertical) | manual_review | 1 | simulated_pass_after_reroll | dry-run placeholder asset requires manual visual review; possible label/geometry mismatch risk |
