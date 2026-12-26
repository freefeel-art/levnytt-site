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
