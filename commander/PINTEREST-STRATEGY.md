# LevNytt Pinterest Operating Model

Pinterest is a **distribution channel** for LevNytt, never a destination. Every
Pin points at a LevNytt-owned page; the site is the conversion asset.

## Current access state (verified 2026-12-27)

- **Active production scheduling & publishing via Community Builder Social Planner API v2:** LevNytt's Pinterest account (`6b2ca9829037044e96a43003_GSInZxexJyODz5tKWVuH_1151232860905492964_profile`) is live and publishing in production via Community Builder Social Planner (`0 €` extra cost; 50 scheduled + 1 published verified live on 2026-12-27 across all 6 public boards). All continuous official-material and event Pins are scheduled through this working Social Planner pipeline.
- **Direct Pinterest v5 API OAuth app:** OAuth app + access/refresh tokens present (`boards:read boards:write pins:read pins:write`), still in Trial tier for direct `POST /v5/pins` (not a blocker because Social Planner API v2 publishes natively to all 6 boards).
- Six PUBLIC boards already exist and map cleanly onto LevNytt content:

| Board | Board ID | Pin class |
|---|---|---|
| NeoLife Kosttillskott | 1151232792187766770 | PRODUCT (supplements/weight) |
| NeoLife Historia | 1151232792187766813 | INFORMATIONAL (brand/history) |
| Vetenskap & Näring | 1151232792187766808 | INFORMATIONAL (science/nutrition) |
| Hälsosam Livsstil | 1151232792187766810 | INFORMATIONAL (lifestyle) |
| Hållbar Städning | 1151232792187766803 | PRODUCT (home care) |
| LevNytt – Hälsa | 1151232792188035184 | INFORMATIONAL (health) |

## Pin classes

1. **PRODUCT PIN** — eligible only when a current NeoLife product has a verified
   dedicated PRODUCT_PAGE. Uses the exact product identity, code and image.
   Destination = the product page (`https://levnytt.se/<slug>`).
2. **INFORMATIONAL PIN** — an existing informational/topic article. Destination
   = the most relevant topic article; never force a topic Pin onto a product page.

## Rules (permanent)

- A Pin must never use one product's image while linking to/describing another.
- Destination, image, product code/name must agree (deterministic validation).
- No invented product facts, benefits or health claims; Swedish; factual.
- No verbatim NeoLife marketing copy.
- **NeoLife official media & compliance rules** (see `docs/NEOLIFE-COMPLIANCE-AND-UTILIZATION-GUIDE.md` & `docs/databank/NEOLIFE-OFFICIAL-RESOURCE-REGISTRY.md`):
  - Approved **Class A** official product images (`product-images-facebook.zip` / `product-images-instagram.zip`) may be used **unmodified**; never edit, crop with text additions, or overlay LevNytt's LV Mark onto official NeoLife assets without written approval from `kundservice@se.neolife.com`.
  - Never use standalone NeoLife/Nutriance/Golden logos without written permission (Class D) and never publish Class C internal distributor assets (Applause, incentives, distributor-only decks/webinars).
  - Every commercial Pin/social post promoting NeoLife products or membership must clearly state `Reklam` and identify the sender as `Oberoende NeoLife-återförsäljare` (Marknadsföringslagen, Konsumentverket, Rulebook Sec. B §7).
  - Strictly forbidden on all social channels: disease treatment/prevention claims, before/after photos, job-offer framing, income guarantees, or posting own sponsor links in comments on NeoLife's official social pages.
  - Golden Home Care promotional Pins/posts must respect CLP Art. 48 hazard transparency and verified Swedish dilution ratios (`Super10/label.pdf`, `LDC/label.pdf`).
- Deduplicate by (destination_url, image, title) in the LevNytt publication
  ledger so a scheduled cycle never republishes the same Pin.
- A second Pin for the same destination is allowed only when it is a genuinely
  distinct angle (e.g. product vs "how to choose" informational).
- Attribution: UTM params (`utm_source=pinterest&utm_medium=social&utm_campaign=levnytt`) on the destination URL.
- Production verification: confirm the created Pin id + destination link.

## Decision integration

- Newly published PRODUCT_PAGE → downstream PRODUCT_PIN opportunity.
- High-value informational articles → INFORMATIONAL_PIN opportunity.
- `pinterest` capability in the Commander loop: evidence → opportunity → decision
  → Pin creation → publication → verify → ledger → learning → prioritization.

## Owner boundary

Continuous Pinterest scheduling and publishing are **not blocked** — they operate autonomously through Community Builder Social Planner API v2 (`schedule_levnytt_official_continuous.py` / `levnytt_neolife_events.mjs` integrated into existing P&P timers). Only optional direct Pinterest v5 API `POST /pins` awaits a Standard Access application (`PINTEREST-DEMO-SCRIPT.md`) if ever needed separately.
