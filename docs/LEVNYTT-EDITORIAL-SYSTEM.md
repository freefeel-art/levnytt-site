# LevNytt Editorial System v1

The Editorial System standardizes reading experience while preserving the job of each page.

## Shared reading rules

- State one user-facing promise in the title and H1; retain a single H1.
- Start with a concise introduction that explains scope, limits, and why the reader should continue.
- Use an H2-led hierarchy; each section answers one question and paragraphs remain scannable.
- Present factual claims with linked or named sources; separate evidence from interpretation.
- Use semantic callouts only for method, warning, definition, or action context. Do not use callouts as decoration.
- Use quotations only with attributable source context.
- Show author, update information, and any applicable disclosure near the reader-facing content.
- Use CTAs only where they extend the page's purpose. A consumer-information page may intentionally use no commercial CTA.
- Use an internal-link cluster for relevant next reading, not arbitrary cross-promotion.
- Use FAQ only when genuine recurring questions are answered by the page.

## Page-purpose contracts

| Content type | Primary reading contract | CTA / disclosure rule |
| --- | --- | --- |
| Consumer information | Explain a defined question without overclaiming | No commercial CTA required; disclose neutrality where relevant |
| Authority / reference | Provide traceable definitions, method, and sources | Prefer internal learning paths |
| Health and wellness | Explain evidence limits and avoid diagnosis/treatment claims | Product/referral CTA requires visible disclosure |
| Product | Explain product scope, price/claim boundaries, and alternatives | Product disclosure required |
| NeoLife product or opportunity | Separate consumer facts from opportunity claims | Sponsored/referral relationship must be explicit |
| Referral / affiliate destination | Explain the reason for the link and relationship | Disclose before the action link |
| Personal authority | Identify the author and role without presenting opinion as evidence | No implied independent verification |

## Swedish voice

Write calm, direct Swedish. Prefer definitions, conditions, and sourceable facts over hype, urgency, or income/health promises. Distinguish what is known, what is limited, and what the reader can verify next.

## Editorial primitives

The Informational Article v1 shell provides eyebrow, byline, punchline, takeaways, callout, method note, responsive table, internal-link cluster, FAQ, author block, disclosure, and CTA primitives. Use only the primitives that support the page contract.

## NeoLife compliance & statutory boundaries (binding)

All LevNytt pages and distributed content must satisfy **both** NeoLife Sweden's Rulebook (`rulebook-se.pdf`, 06-2023) and Swedish/EU law (strictest rule wins; full matrix in `docs/NEOLIFE-COMPLIANCE-AND-UTILIZATION-GUIDE.md`):

- **Independent distributor identification (Rulebook Sec. B §5–§7 & Summary #5):** The site must clearly identify itself as belonging to an **`Oberoende NeoLife-återförsäljare`** with full name (`Jarmo Halonen`), contact details, and a privacy/GDPR notice (Sec. B §16). Never mimic NeoLife's official site layout or include NeoLife trademarks in domain names.
- **Commercial transparency (Marknadsföringslagen & DSS/SELDIA):** Mark commercial posts and NeoLife-linked promotions clearly (`Reklam` + `Oberoende NeoLife-återförsäljare`). Never mix non-NeoLife commercial products, competing business opportunities, or political/religious organizations onto LevNytt (Rulebook Sec. B §12–§14).
- **Evidence separation (3-tier scientific framework) & Public Pricing Rules:** Separate *(1) general nutrition science* (Livsmedelsverket, NNR 2023, EFSA), *(2) ingredient-level research*, and *(3) finished NeoLife-product studies* (verified primary journals/PMIDs, sample sizes, methods, and honest context — evaluate studies on methodology rather than dismissing manufacturer funding). Manufacturer Swedish `label.pdf` and `cust_pricelist-se.pdf` are the primary SSOT for product specs and public customer prices (`content/products/entities/*/sv.json` & `prices.json`). Always separate **explicit NeoLife prohibitions** (e.g. Rulebook SE Sec. B §21 banning public wholesale SEK prices without login) from **explicit permissions** (customer prices, Smart Kits, unmodified official videos with external price-date notice when legacy prices appear) and **own interpretations** (user-adjustable `15–25 %` illustrative consumer calculators with real shipping/fee math and honest return-rights comparison; avoid unnecessary over-restriction while staging for Sec. B (b) approval when required).
- **Swedish authority & cross-article consistency (2026-12-27):** Nutrient intake recommendations must follow current Swedish **Livsmedelsverket / NNR 2023** guidelines (clearly distinguished from EU label DRI/NRV). Related cluster articles covering the same ingredient or study (such as magnesium glycinate and sleep) must present consistent, balanced conclusions without contradicting one another. Calculators must include static HTML examples/tables readable without JavaScript for accessibility and SEO/GEO. Cumulative manufacturer sustainability estimates without a published calculation basis (e.g. 700 million bottles) must be explicitly labeled as manufacturer estimates.
- **Separate Technical vs Factual QA reporting:** Technical validation (`validate-rebuild.py`, `audit-production-ui.py`, `audit-production-links.py`) verifies markup/links only; factual compliance is verified and reported separately via `python3 content/products/scripts/validate_product_references.py --factual-qa` (`docs/reports/factual-qa-report.md`). Never publish unverified facts as confirmed, and report verified coverage vs gradual backlog transparently.
- **Claims, testimonials & opportunity:** No medical/disease claims, no before/after photos, no unverified customer quotes without written consent (Rulebook Sec. B §9–§10), and no income promises or recruitment-only framing (Sec. B §11, §24–§25, Sec. C §5; always include NeoLife's non-guarantee disclaimer when explaining the compensation plan).
- **Official asset rights (A/B/C/D):** Follow `docs/databank/NEOLIFE-OFFICIAL-RESOURCE-REGISTRY.md`. Never edit, crop, subtitle, or stamp LevNytt logos onto official NeoLife files without written permission (`kundservice@se.neolife.com`), and never publish Class C internal distributor materials.


## Social production and January visibility

Apply the production preflight, approved deep-green (`#1B4332`) & light-gold (`#E8C870`) visual standard (`docs/BRAND-DESIGN-SYSTEM.md`), message-type disclosure matrix and January 08/12/18 windows in [the canonical NeoLife utilization guide](NEOLIFE-COMPLIANCE-AND-UTILIZATION-GUIDE.md#production-preflight-visual-standard-and-proportionate-social-disclosure). The registry is checked before all original and NotebookLM topic work; legacy generic fact-card generation is retired. Preserve accepted media and keep flexible weekly windows for new approved work.
