# Brand Shoot Kit

**An end-to-end AI brand photo shoot operator for ecommerce. Turn a product URL into a full website / PDP / lifestyle / email / social / marketplace image library, with QA, reroll, channel exports, and a magic-moment review frontend.**

For ecommerce brands that need a real catalog of website and organic visuals. It doesn't make ads. When you want ads, it hands its approved shots to [StealAds](https://stealads.ai).

Plain `SKILL.md` skills plus stdlib Python scripts. Works with any agent that reads skills: Claude Code, Claude Cowork, Codex, and others.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Agent Skills](https://img.shields.io/badge/Agent-Skills-blue)](#quick-start)
[![Works with Claude Code](https://img.shields.io/badge/Works%20with-Claude%20Code-7c3aed)](https://claude.com/product/claude-code)

---

## What It Does

```text
URL → Scout → Preserve → Shot Plan → Generate → QA → Reroll → Export → Review Frontend
                                                                    ↘ StealAds handoff (optional, for ads)
```

Give it a product URL. The agent does the rest:

1. **Scouts** the page and extracts product facts, real product imagery, and brand cues
2. **Preserves** what cannot change: package geometry, label text, claim copy, product count
3. **Audits** the visual gaps in the brand's existing gallery
4. **Plans** a 12-shot pack across PDP, lifestyle, social, email, and marketplace
5. **Generates** ratio-aware images at the dimensions the channel actually wants
6. **QA-scores** every frame against a 6-criteria rubric, no vibes
7. **Rerolls** failures with rewritten prompts and the same product reference
8. **Exports** channel-ready assets with manifest metadata
9. **Renders** a static `index.html` review frontend so you can ship the run, not the JSON
10. **Hands off** the approved shots to StealAds as brand images and an ad campaign, if you want ads

Not a prompt dump. Not an ad creative tool. Not an ad-spy workflow. Not "make a pretty product image."

**A controlled brand photo shoot system for ecommerce website, catalog, lifestyle, and organic channel assets.**

> 👀 **See the output first:** every run produces `<packet>/index.html` — a premium gallery with images, QA scores, exports, reference, and provenance. Open it in a browser to see what a finished shoot looks like.

---

## Why This Exists

Ecommerce brands need a much bigger visual library than traditional shoots can produce. PDP heroes, label detail, hand-held scale proof, lifestyle, email heroes, social crops, marketplace-safe assets, seasonal variants, bundle layouts, blog and content imagery, app store screenshots. A single studio day cannot keep up with the visual surface area of a modern ecommerce brand's website and organic channels.

Generic AI is fast, but it breaks the things brands actually care about: package geometry, label text, claims, product count, and brand cues. One round of "make me a hero image" produces a pretty render of a product that does not legally exist.

I built Brand Shoot Kit to put product truth first. Every run starts from source-page evidence and a real product reference image, then wraps generation in QA, reroll, export, and human review. It is the part of the workflow most AI image tools skip: the part that decides what to shoot, what must be preserved, and what counts as good enough to ship.

This is the brand photo shoot for your website, your catalog, your email, your organic social, and your marketplace listings. It is *not* an ad creative tool. If you want competitive ad intelligence and ad creative production, that is what [StealAds](https://stealads.ai) is for. Clean lanes, connected on purpose.

I'm open-sourcing it because every ecommerce brand running a real catalog deserves a production loop, not a prompt.

---

## What a Real Run Looks Like

Live proofs across four very different categories, each one used to harden a different failure mode.

| Brand / Category | Result | What was proven |
|---|---:|---|
| **Grüns / supplements** | **12 / 12 live QA pass** | Full ratio-aware 12-shot library across `1:1`, `4:5`, `9:16`, `16:9` |
| **Rhode / skincare** | **3 / 3 live QA pass** | Reference selector avoided cross-sell drift, primary product fidelity preserved |
| **Blueland / cleaning kit** | **3 / 3 live QA pass** | Multi-product kit references and packaging constraints stayed stable |
| **Stumptown / coffee** | **3 / 3 live QA pass after fix** | Selector now prefers JSON-LD/Shopify product imagery, suppresses mug/beans/story-art drift |

The important part: when a category exposed a weakness, the system got better. Stumptown first failed because story art was selected as the reference. The selector now prefers JSON-LD/Shopify product images and coffee prompts enforce bag label/artwork dominance. Each new brand sharpens the kit for the next one.

---

## The Magic Moment Frontend

Every end-to-end run emits a static showpiece frontend at the packet root:

```text
<packet>/index.html
```

Offline-safe. Relative paths. Drop the folder anywhere and the page still works.

It includes:

- premium gallery layout with all generated images front and center
- product, brand, and run-status hero
- approve / reroll / reject summary
- filterable image cards
- QA status with weighted scores
- product accuracy, commerce usefulness, brand fit, realism, clarity, and artifact-risk breakdown per shot
- requested ratio and final dimensions
- rendered export links by channel
- reference-image panel
- command and provenance summary
- legacy review artifacts preserved under `assets/review/`

This is what you show someone. Not the JSON. Not the terminal output. The frontend.

---

## The 9 Skills

Brand Shoot Kit ships as cooperating modules under `skills/`, not one monolithic prompt. Each skill has a deterministic input/output contract and at least one runnable script.

| Skill | What it does |
|-------|--------------|
| `brand-scout` | Pulls product facts, page evidence, source images, and structured extraction from the product URL |
| `product-preservation` | Builds the must-preserve brief: package geometry, label text, claims, product count |
| `visual-gap-audit` | Compares the brand's existing visuals to a healthy ecommerce shot library and prioritizes gaps |
| `shoot-director` | Picks a direction and produces a category-aware 12-shot plan across PDP, lifestyle, social, email, marketplace |
| `prompt-factory` | Turns the shot plan into shot-specific prompts with scale, human, context, and negative constraints |
| `qa-reroll` | Scores each frame against the 6-criteria rubric and reruns failures with rewritten prompts |
| `export-packager` | Renders channel-ready dimensions and writes a manifest the frontend can link from |
| `memory-writer` | Stores what to preserve, avoid, and prefer next time |
| `stealads-handoff` | Sends QA-approved shots to StealAds as brand images and starts an image campaign that features them, with a cost preview before anything is spent |

Each skill is a plain markdown SKILL.md plus scripts. Any agent framework that reads skills can run this kit.

---

## What the Pipeline Produces

A full packet includes:

| Artifact | Purpose |
|---|---|
| `scout.json` | Product facts, page evidence, source images, structured extraction |
| `preservation.json` | Must-preserve packaging, label, claim, and geometry constraints |
| `visual-gaps.json` | What the current brand gallery is missing |
| `shoot-plan.json` | Category-aware PDP / lifestyle / social / email / marketplace shot plan |
| `prompts.json` | Shot-specific prompts with scale, human, context, and negative constraints |
| `assets/generated/*` | Generated images plus generation manifest |
| `assets/generated/qa-results.json` | QA scores, reasons, and reroll queue |
| `assets/generated/reroll-manifest.json` | Reroll attempts and final status |
| `assets/exports/**` | Channel-rendered assets with dimensions metadata |
| `assets/review/contact-sheet.html` | Legacy-compatible review dashboard |
| `stealads/stealads-handoff.json` | Approved shots packaged for StealAds (no network, no spend) |
| `index.html` | Primary magic-moment frontend |

---

## Quick Start

### Prerequisites

- `bash` and `python3`
- (For live mode) `OPENAI_API_KEY`
- (Optional) An agent that reads skills (Claude Code, Cowork, Codex) to drive the kit conversationally
- (Optional) The [StealAds](https://stealads.ai) connector, to turn approved shots into ads

### 1. Clone and install

```bash
git clone https://github.com/TheMattBerman/brand-shoot-kit.git
cd brand-shoot-kit
./install.sh                     # installs into ~/.claude/skills/ (add --codex for ~/.codex/skills/)
```

### 2. Validate the environment

```bash
./doctor.sh
./evals/run.py
```

### 3. Run a no-spend dry proof

```bash
./scripts/run-live-proof.sh \
  --dry-run \
  --url "https://example.com/products/sample" \
  --out ./output/live-proof-dry/sample \
  --max-shots 3
```

Open the result:

```text
./output/live-proof-dry/sample/index.html
```

### 4. Run a capped live proof

```bash
./scripts/run-live-proof.sh \
  --live-confirm \
  --url "https://REAL_PRODUCT_URL" \
  --out ./output/live-proof/real-product/$(date +%F) \
  --max-shots 3 \
  --reroll dry
```

Live mode requires `OPENAI_API_KEY` and explicit `--live-confirm`. Default `--reroll dry` exercises the reroll path without burning extra paid calls.

### 5. Scale to the full 12 shots

Once the 3-shot proof reads cleanly in `index.html`, drop `--max-shots` and run the full pack. See [LIVE-PROOF-PLAYBOOK.md](./LIVE-PROOF-PLAYBOOK.md) for the calibration loop.

---

## Ratio-Aware Generation

Shots do not just say they are different sizes. They actually render that way. The current GPT Image models render each ratio natively, so nothing is cropped:

| Requested Ratio | Rendered At | Final Dimensions |
|---|---:|---:|
| `1:1` | `1024 × 1024` | `1024 × 1024` |
| `4:5` | `1024 × 1280` | `1024 × 1280` |
| `9:16` | `1152 × 2048` | `1080 × 1920` (with Pillow) |
| `16:9` | `2048 × 1152` | `1920 × 1080` (with Pillow) |

Without Pillow, 9:16 and 16:9 ship at the native size, which is already the exact ratio. Older fixed-size models (`--model gpt-image-2`) fall back to center crops.

---

## Image Models

| Tier | Model | When |
|---|---|---|
| `standard` (default) | `gpt-image-2.6-flare` | Fast, high-quality everyday generation. Use it for most shoots. |
| `premium` (opt-in) | `gpt-image-2.6-sunburst` | OpenAI's most capable image model. Slower; use it for hero shots and hard labels. |

```bash
./scripts/run-live-proof.sh --live-confirm --url "$URL" --out "$OUT" --tier premium   # opt in to Sunburst
./scripts/run-live-proof.sh ... --quality xhigh                                        # auto|low|medium|high (default)|xhigh|max
```

`--model <id>` on `generate-images.py` overrides the tier with any model id.

Each generation entry records `requested_ratio`, `provider_size`, `final_dimensions`, `postprocess_mode`, `reference_image_path`, `reference_image_url`, and `image_sha256` so the frontend can prove what was made and what it was made from.

---

## Reference Selection

Bad references make bad product shots. The selector prefers actual product or package imagery and suppresses:

- logos and icons
- nutrition / facts panels
- trust badges
- review graphics
- cross-sell products
- story / tout art
- mug or beans-only coffee context
- accessories and phone cases

For Shopify-style stores, structured JSON-LD and product JSON images get priority because they often contain the cleanest reference.

Manual override is always available:

```bash
./scripts/generate-images.py \
  --packet <packet-dir> \
  --live \
  --reference-image ./path/to/product.png
```

Codex native image generation is agent-mediated, not a local API call. To prepare a native handoff without spending API credits:

```bash
./scripts/generate-images.py \
  --packet <packet-dir> \
  --provider codex-native \
  --limit 3
```

This writes `assets/generated/generation-manifest.json` plus `assets/generated/native-generation-requests.json`. Entries stay `awaiting_agent_generation` until Codex generates the files at the listed `output_path` values and updates provenance.

---

## QA + Reroll Loop

Live QA shows a vision model **the real product reference image next to the generated frame**, plus the preservation brief, and scores each frame across six weighted criteria:

| Criterion | Weight |
|---|---:|
| Product accuracy | 30% |
| Commerce usefulness | 20% |
| Brand fit | 15% |
| Scene realism | 15% |
| Visual clarity | 10% |
| Artifact risk | 10% |

Hard gates on top of the weighted score:

- **Product accuracy below 85 fails**, however good the rest looks.
- **Only live, reference-compared QA can pass a shot.** Without `--live`, QA uses simulated scores that never look at the image. That mode exists so the evals and dry runs can exercise the pipeline, and it sends every real image to `manual_review`.
- **No reference, no live run.** Live generation refuses to start without a real product reference image unless you pass `--allow-no-reference`.

Reroll flow:

```text
Fail → Rewrite Prompt → Regenerate With Same Reference → Re-score → Pass or Exhaust
```

The point is not to pretend every AI output is good. The point is to catch failures before a human has to.

---

## Cost Comparison

| The Old Way | The Agent Way |
|-------------|--------------|
| Studio day rental: $2,000 | OpenAI image API: ~$0.10 per shot |
| Photographer: $2,500 | Brand Shoot Kit: free |
| Stylist + props: $1,200 | Your agent: the one you already use |
| Model + makeup: $1,500 | QA + reroll: built in |
| Retoucher (12 shots): $1,800 | Human review: 10 minutes |
| Reshoot if a shot fails: another $2,000+ | Reroll loop: included |
| Time to deliver: 2-4 weeks | Time to deliver: 30 minutes |
| **One shoot: ~$11,000** | **One full 12-shot packet: ~$1.50** |

A real photo day still wins for hero brand campaigns and the once-a-quarter centerpiece shoot. Brand Shoot Kit wins for the other 90% of the visuals an ecommerce brand actually needs every month: PDP secondary images, lifestyle variants, label detail, email heroes, marketplace listings, blog and content imagery, seasonal variants, and bundle layouts.

---

## API Keys and What's Free

| Level | APIs | What Works |
|-------|------|------------|
| **Dry run** | None | Full pipeline, fixtures, golden runs, frontend, no images generated |
| **Live image generation** | `OPENAI_API_KEY` | Real generation, real QA, real exports |
| **Optional scout enrichment** | `FIRECRAWL_API_KEY` | Cleaner page extraction on stubborn sites |
| **Optional alt providers** | `GOOGLE_AI_API_KEY`, `REPLICATE_API_TOKEN` | Drop-in alternatives for image generation |
| **Optional social scouting** | `APIFY_API_TOKEN` | Pull additional brand reference imagery |

See `.env.example` for the full env shape. Start at $0 with `--dry-run` and the deterministic fixtures, then add `OPENAI_API_KEY` when you want live shots.

---

## Scrapers

Brand Shoot Kit ships two scout scrapers behind a single dispatcher.

- **curl** (default when `FIRECRAWL_API_KEY` is unset). Stdlib-only. Best for Shopify-like pages with embedded JSON-LD.
- **firecrawl** (default when `FIRECRAWL_API_KEY` is set). Uses Firecrawl `/v2/scrape` with JSON-schema product extraction (`brand`, `product_name`, `price`, `variants`, `claims`, `ingredients`, `packaging_description`, `main_image_url`, `product_image_urls`) and image filtering via `onlyMainContent` + `excludeTags`. Better for JS-rendered, lazy-loaded, or non-Shopify sites.

**Dispatcher precedence** (first match wins):

1. `--scraper {auto,curl,firecrawl}` flag on `run-brand-shoot.py` / `run-live-proof.sh` / `scripts/modules/brand_scout.py`.
2. `BSK_FORCE_SCRAPER` env var (also used by `./evals/run.py` to keep evals offline).
3. `FIRECRAWL_API_KEY` set → `firecrawl`.
4. Default → `curl`.

**Live spend gate.** Setting `FIRECRAWL_API_KEY` engages Firecrawl on every keyed run. Each scout-stage run prints a banner: `[scout] scraper=firecrawl  endpoint=/v2/scrape  est_credits=~1  url=…` so the operator can see what's about to be charged before any other stage runs. `./doctor.sh` also flags this when the key is set.

**On failure.** Firecrawl errors exit code 2 with a one-line recovery hint. Re-run with `--scraper curl` to use the curl fallback for that run, or `unset FIRECRAWL_API_KEY` to default to curl going forward.

**Provenance.** Every `scout.json` carries a `scrape_provenance` object recording which adapter ran, when, with what cost. The packet's `index.html` review frontend renders a one-line "Scout: …" label so the deliverable proves what produced it.

**Catalog mode (future).** This adapter pattern is the foundation for multi-product fan-out from a domain or collection URL. Out of scope for this release.

---

## Category Coverage

Deterministic fixtures and golden runs currently cover:

- **coffee** — bag label and artwork dominance, no mug/beans drift
- **skincare** — primary product fidelity, no cross-sell drift
- **supplements** — pouch, sachet, gummy, and mixed-format coverage
- **cleaning kits** — multi-product kit references and packaging consistency

Category logic includes shot taxonomy, preservation constraints, scene hints, negative constraints, and reference-selection guardrails. New categories add a fixture, a few rules, and an eval. They do not require touching the pipeline.

---

## Core Commands

| Command | Job |
|---|---|
| `./scripts/run-live-proof.sh` | Full end-to-end proof runner |
| `./scripts/run-brand-shoot.py` | Build packet strategy artifacts |
| `./scripts/generate-images.py` | Generate ratio-aware images |
| `./scripts/qa-images.py` | Score outputs |
| `./scripts/reroll-failed.py` | Reroll failed or manual-review shots |
| `./scripts/export-packager.py` | Render and export channel assets |
| `./scripts/package-review-artifacts.py` | Build `index.html` and review artifacts |
| `./scripts/stealads-handoff.py` | Package approved shots for StealAds (local only, no spend) |
| `./evals/run.py` | Deterministic contract / eval harness |
| `./doctor.sh` | Environment and end-to-end sanity check |

---

## File Structure

```text
brand-shoot-kit/
├── README.md                    # You're here
├── SKILL.md                     # Root orchestrator skill (agent entrypoint)
├── SUITE.md                     # Module graph and stage contracts
├── SPEC.md                      # Full product spec and build plan
├── LIVE-PROOF-PLAYBOOK.md       # The calibration loop from 3 shots to 12
├── REVIEW.md                    # Review notes and decisions
├── VERSION
├── doctor.sh                    # Environment + sanity check
├── install.sh                   # Install skills into ~/.claude/skills/ (and --codex)
├── uninstall.sh
├── .env.example
├── skills/                      # ← THE CORE (works with any agent)
│   ├── brand-scout/
│   ├── product-preservation/
│   ├── visual-gap-audit/
│   ├── shoot-director/
│   ├── prompt-factory/
│   ├── qa-reroll/
│   ├── export-packager/
│   ├── memory-writer/
│   └── stealads-handoff/
├── scripts/                     # Pipeline + module entrypoints
│   ├── run-live-proof.sh
│   ├── run-brand-shoot.py
│   ├── generate-images.py
│   ├── qa-images.py
│   ├── reroll-failed.py
│   ├── export-packager.py
│   ├── package-review-artifacts.py
│   ├── reference_selector.py
│   ├── scout-structured.py
│   └── modules/                 # Per-module owner entrypoints
├── references/                  # Rubrics, guidance, module contracts
├── evals/                       # Deterministic harness and fixtures
├── examples/                    # Golden runs and sample inputs
└── output/                      # Generated run packets (gitignored)
```

---

## Non-Negotiables

Hard rules baked into every stage:

1. **Product truth beats aesthetics.** A pretty image of the wrong package is a failure.
2. **Diagnose before generating.** Scout, preserve, and audit gaps before any prompt is written.
3. **The frontend is the deliverable.** Not the JSON. Not the terminal. The `index.html`.
4. **Live mode is gated.** `--live-confirm` plus `OPENAI_API_KEY` plus capped shot count. No accidental spend.
5. **QA is the gate, not a suggestion.** Only live QA against the reference image can approve a shot. Failed shots get a reroll, not a pass.
6. **Reference imagery is real or the run does not start.** No story art, no tout art, no logos masquerading as packaging.

---

## The Big Idea

The future of ecommerce creative is not one magic prompt.

It is a production loop:

```text
Real product evidence → constrained generation → automated QA → channel exports → human taste → reusable memory
```

Brand Shoot Kit is that loop in repo form.

---

## Send the Shoot to StealAds (for ads)

Brand Shoot Kit still doesn't make ads. When you want ads, it hands its approved images to [StealAds](https://stealads.ai):

1. **Brand images.** QA-approved shots are uploaded as StealAds brand images (product, lifestyle, model). With your OK, the most accurate product shot becomes the brand's primary product image, so every StealAds ad starts from a label-accurate product.
2. **Campaign.** StealAds makes an image campaign that features that product image, in the ratio you pick. You see a cost preview and approve it before any credits are spent.

```bash
./scripts/stealads-handoff.py --packet <packet>   # runs automatically in run-live-proof.sh
```

Then tell your agent (with the StealAds connector): *"send this shoot to StealAds"*. The `stealads-handoff` skill takes it from there. The packet's `index.html` gets a "Turn the approved shots into ads" panel showing what's queued and what's already in StealAds.

Only shots that passed live, reference-compared QA are handed off. `--include-unverified` adds real images still in manual review, clearly flagged.

**Image size.** The StealAds connector takes images two ways: inline upload (up to 512 KiB) or import from a public HTTPS URL (up to 10 MiB). Host the packet and pass `--public-base-url https://…/<packet>` to send full-resolution files by URL. Otherwise the handoff makes an upload copy under 512 KiB: a JPEG when Pillow is installed, and the original file when it's already small enough.

---

## More Kits

Run this alongside the rest of the kit set for a full brand and growth loop. Each kit owns its lane:

- **[Creator Breakout Kit](https://github.com/TheMattBerman/creator-breakout-kit)** — Strategy layer that finds breakout creator angles, hooks, and concepts before you pay to source or produce
- **[SEO Kit](https://github.com/TheMattBerman/seo-kit)** — AI agent that finds keywords, writes content, builds backlinks, monitors rankings, and self-improves
- **[Outcome Kit](https://github.com/TheMattBerman/outcome-kit)** — Finds fake winners, real winners, and conversion leaks across ads, pages, and outcomes
- **[StealAds](https://stealads.ai)** — Competitive ad intelligence and ad creative. The ads lane. Brand Shoot Kit feeds it product-accurate images instead of making ads itself.

Brand Shoot Kit feeds the website and the organic channels. The shoot becomes the PDP hero, the article image, the landing page asset, the email hero, the marketplace listing, and the organic social post. For the paid ad, it hands off to StealAds.

---

## License

MIT License. See [LICENSE](LICENSE). Use it, fork it, build on it.

---

## About

Built by [Matt Berman](https://twitter.com/themattberman).

- 🐦 Twitter / X: [@themattberman](https://twitter.com/themattberman)
- 📰 Newsletter: [Big Players](https://bigplayers.co)
- 🏢 Agency: [Emerald Digital](https://emerald.digital)

This is for operators who need a real visual production system, not another prompt.

---

*Star the repo if this helps. It tells me to keep building.*
