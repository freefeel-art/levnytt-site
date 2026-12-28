# LevNytt NeoLife Product-Content Policy

**Coverage invariant:** every current product in the Swedish NeoLife catalog must
eventually have its own dedicated LevNytt product page. This is not conditional
on search volume; search/GSC/DataForSEO evidence determines *priority and
optimization strategy*, never whether a current product deserves coverage.

## Product identity is by code, not keyword

- Product identity is matched by the official **NeoLife product code**
  (`neoLife_code`) from the Product Entity System
  (`content/products/entities/<canonical_id>/sv.json`).
- Two products are never merged merely because they address the same generic
  topic. For example:
  - generic C-vitamin guide = **TOPIC_PAGE**
  - Sustained Release Vitamin C, code **551** = one PRODUCT
  - All C, code **552** = another PRODUCT

## Classification rules

| Status | Meaning |
|---|---|
| `DEDICATED_PAGE_EXISTS` | a page whose slug matches the entity and whose `<h1>` names the product itself (`NeoLife <product>`), not a topic question |
| `MENTIONED_ONLY` | the product is mentioned inside a topic page or another product's page, but has no dedicated product page |
| `NO_CONTENT` | no page references the product at all |
| `CONTENT_INCOMPLETE` | a dedicated page exists but its facts are stale or missing against current official NeoLife documentation |
| `PRODUCT_NO_LONGER_CURRENT` | the product is no longer in the current Swedish catalog |

A **topic page** never satisfies `DEDICATED_PAGE_EXISTS`, and one NeoLife
product's page never satisfies coverage for a different NeoLife product.

## Production rules

- Before every original topic, including NotebookLM and social work, query the existing resource registry (`scripts/levnytt_official_continuous.py --source-topic TOPIC`): presentations, Snabba fakta, labels, pictures, videos, research, social packs, SAB and history. Reuse suitable public A/B assets unchanged before commissioning a generic replacement. Internal C files remain internal; verified factual research is separated from public asset rights. Follow the canonical utilization guide for navy/champagne/warm-white own visuals, weekly flexible windows and message-type disclosure.
- Before producing a page, confirm the exact product identity/code against the
  current official NeoLife documentation (authenticated back office), and
  against the entity's `neoLife_code`, image, package size and shop path.
- Never reuse another similar product's image.
- Never produce a duplicate when a dedicated page already exists.
- Authoritative NeoLife product materials (official Swedish `label.pdf` on `se.neolifeshop.com` and MyOffice `Snabba fakta` PDFs) are the primary source of truth for product facts; absence of a fact is `UNKNOWN`, never invented.
- Always check the canonical registry (`docs/databank/NEOLIFE-OFFICIAL-RESOURCE-REGISTRY.md` / `research/product-db/neolife-official-resource-registry.json`) and compliance guide (`docs/NEOLIFE-COMPLIANCE-AND-UTILIZATION-GUIDE.md`) before embedding, linking, or citing any official NeoLife material:
  - **Class A** (public Swedish `label.pdf`, approved FB/IG product photo ZIPs, customer flyers `till kund`, official Swedish product videos, `Kundprislista`, `Produktkatalog`): publish or link **unmodified** only. Never edit, crop, subtitle, translate, or overlay LevNytt logos onto official NeoLife files without written approval from `kundservice@se.neolife.com`.
  - **Class B** (`Snabba fakta`, `News You Can Use`, `Lifestyle Magazine`, `Certificate_COSMOS_2027.pdf`, English SAB videos, `Kompensationsplan`): usable only after verifying against the current Swedish `label.pdf` and filtering every claim through EU Regulation 1924/2006 & 432/2012 (strictest rule wins; never copy non-compliant distributor slide wording).
  - **Class C** (`Återförsäljarprislista`, Zoom/Vimeo webinar recordings, `-distr-` PPTX/flyers, `Applause`, `Incentives`, `Event`, `Formulär`, `Regelboken`): strictly internal — **never** publish publicly.
  - **Class D** (unclear rights, Golden SDS, Golden Soft label revision, Insta-Lift Eye Gel carton INCI, bulk cloud-AI ingestion of proprietary PDFs, public ÅF-price display, standalone NeoLife logos): do not rely on publicly until written confirmation from `kundservice@se.neolife.com`.
- **Mandatory statutory product disclosures:**
  - **Supplements (EU 1924/2006 & 432/2012 + Rulebook Sec. A §5e, Sec. B §27–§28):** Food, not medicine; usage recommendations must match the official Swedish label verbatim; no disease diagnosis, treatment, or prevention claims.
  - **Golden Home Care (CLP Reg 1272/2008 Art. 48 + Rulebook Sec. A §5d):** Always disclose label hazard warnings, signal word (*Varning*), H-phrases, dilution ratios, and UFI on product pages/ads (linking an SDS alone does not satisfy CLP Art. 48).
  - **Nutriance / Cosmetics (EU 1223/2009):** Verify INCI directly from official `label.pdf` (e.g. Nutriance shampoos/shower gel contain SLES — never claim sulfate-free); apply COSMOS Organic (`Certificate_COSMOS_2027.pdf`, valid until 2028-03-31) strictly to the 9 certified Nutriance Organic products.
- **60-day update duty (Rulebook Sec. B §17):** Reflect NeoLife product, label, or catalog changes within 60 days of official notice.

## Permanent Source-Grounded Factual QA Gate (Separate from Technical Validation)

Technical validation (`scripts/validate-rebuild.py`, `scripts/audit-production-ui.py`, `scripts/audit-production-links.py`) checks HTML, CSS, metadata, JSON-LD syntax, and link contracts only. It **never** certifies factual accuracy. Every product or science release must also pass the separate Factual QA Gate:

```bash
python3 content/products/scripts/validate_product_references.py --factual-qa
```

Binding source-of-truth hierarchy and verification rules:
1. **Official Swedish product labels (`label.pdf`)** are the primary SSOT for packaging, dosage, composition, INCI, and warnings — synced into `content/products/entities/<canonical_id>/sv.json` (`verified_label_facts`).
2. **Official Swedish Customer Pricelist (`cust_pricelist-se.pdf`)** is the primary SSOT for all public prices (`content/products/prices.json`). Distinguish explicit rules from interpretations:
   - **Explicit prohibition (Rulebook SE Sec. B §21):** Exact distributor wholesale prices (`ÅF-pris` in SEK) must never be published without password login — neither visibly in HTML nor hidden in public JS/JSON files.
   - **Explicit permissions:** Recommended customer prices (`cust_pricelist-se.pdf`), public registration Smart Kits (`525 / 965 / 1 045 kr`, Sec. B §25), public shipping terms, and unmodified official NeoLife videos (Sec. B §19–§20; for legacy VFM videos containing recording-time prices, place the exact external Swedish price-date notice outside the video without editing the video).
   - **Own interpretation / commercial calculator discipline:** Rulebook SE does not prohibit consumer-input illustrative calculators. Keep the calculator simple and consumer-first: user-entered monthly spend, user-adjustable `15–25 %` example discount (no fixed NeoLife discount claim), real registration fees (`525/500 kr`), simple user-adjustable shipping estimate, explicit return-rights differences, honest output when staying a regular customer is cheaper, and zero internal distributor mechanics (`PV`, `250 PV`, `Stående order`). Never claim NeoLife has approved the site or calculator unless written approval is actually received.
3. **EU/SE statutory law** (EU 1924/2006 & 432/2012, EU 1223/2009, CLP 1272/2008 Art. 48, Konsumentverket, Livsmedelsverket) governs all commercial claims and mandatory label warnings (CLP, EGCG ≥800 mg/day, caffeine, anticoagulant/pregnancy warnings).
4. **Primary scientific publications & 3-tier evidence separation:** Separate *(1) general nutrition science*, *(2) ingredient-level research*, and *(3) finished NeoLife-product studies* (with exact journals, PMIDs, sample sizes, methods, and honest context — evaluating studies on methodology and documentation rather than dismissing manufacturer funding).
5. **Unverified facts are never published as facts** (`UNKNOWN` / `NOT VERIFIED`).
6. **Swedish authority baseline & cross-article consistency (2026-12-27):** Always use current Swedish/Nordic intake recommendations (**Livsmedelsverket / NNR 2023**, e.g. Vitamin C 95 mg women / 110 mg men, clearly separated from EU 80 mg label DRI — never copy UK NHS or US values into Swedish guides). Keep research conclusions consistent across all cluster articles covering the same compound (e.g. magnesium bisglycinate sleep RCT `Schuster et al., 2025`, `PMC12412596`: small statistically significant effect mainly at low dietary intake).
7. **Unified Swedish fact boxes, static calculator fallbacks & manufacturer estimates (2026-12-27):** Render unified Swedish product fact boxes (`data-ln-verified-facts="v1"` / `data-ln-official-docs="v1"`) exclusively from the existing SSOT (`content/products/entities/*/sv.json` + `prices.json`, never a parallel product database). Always pair interactive calculators with static HTML calculation examples and tables readable without JavaScript (for consumers and SEO/GEO). Clearly label cumulative manufacturer estimates lacking a public audit/methodology (such as NeoLife's 700 million plastic bottles estimate for Super 10) as manufacturer-published estimates alongside transparent per-bottle dilution math.
8. **Separate reporting:** Always report **Technical Validation** (`validate-rebuild.py` / UI / links) and **Content & Factual QA** (`docs/reports/factual-qa-report.json` & `.md`, including explicit coverage vs gradual backlog) separately.
