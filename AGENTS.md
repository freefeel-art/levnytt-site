# LevNytt.se — Independent Operating Rules & Authority

**Status:** INDEPENDENT PROJECT (Owner decision 2027-01-02)  
**Domain:** `https://levnytt.se/` | **Market:** Sweden (`sv-SE`) | **Sponsor-ID:** `41-830928` (`0410830928` Exigo)  
**Canonical Commercial Ops:** `docs/AUTONOMOUS-COMMERCIAL-OPS.md`  
**NeoLife Compliance & 282-Asset Library:** `docs/NEOLIFE-COMPLIANCE-AND-UTILIZATION-GUIDE.md`  
**Visual Brand System:** `docs/BRAND-DESIGN-SYSTEM.md`

---

## 1. Independent Identity & Business Model

LevNytt (`levnytt.se`) is a **completely independent Swedish consumer education platform** about NeoLife (nutrition, personal care, home care, and direct selling). It is **not** governed by Profit & Privilege, OLSP, MLM Training, Chatbot Guides, or Cashbackkollen.

- **Zero Profit & Privilege presence:** `Profit & Privilege` and the `P&P` emblem must never appear on `levnytt.se`, in favicons, OG images, brand marks, social profiles, emails, or JSON-LD schemas. Never cross-promote other brands or non-NeoLife opportunities (NeoLife Rulebook SE Sec. B §12–§14).
- **Core principles:** *Value Before Profit. Consult, Don't Sell.* / *Förstå först. Bestäm sedan.*
  - Consumption already exists. Recommendation already exists. LevNytt never creates artificial demand or pressures purchases.
  - **Price is what you pay; value is what you get.** LevNytt is an evidence-first consumer value and quality guide, not a discount or price-comparison site.
  - **Three voluntary choices (plus a fourth equally respected choice):** (1) ordinary customer price, (2) distributor wholesale price for own use, (3) voluntary business building — and the full right to change nothing.
  - **Owner's ~30 years of NeoLife experience:** Reflected in calm, honest, hype-free editorial authority (`/om-oss`, `/den-fundersamma-mannen`), while the conversion journey remains self-service and educational without creating a founder-dependent 1-to-1 sales bottleneck.
- **Commercial transparency:** Always disclose `Reklam` and `Oberoende NeoLife-återförsäljare (Jarmo Halonen, Sponsor-ID 41-830928)` per `docs/NEOLIFE-COMPLIANCE-AND-UTILIZATION-GUIDE.md`. Never make unauthorized health claims (EU 1924/2006 & 432/2012), income promises, competitor attacks, or unverified superiority claims.
- **Language:** Public content in calm, natural Swedish (`sv-SE`); code, commits, and technical docs in English; Owner reporting in Finnish.

---

## 2. Locked Visual Identity (Owner Verified 2027-01-02)

LevNytt's approved visual identity across all web and social channels is **Deep Green & Gold** (matching `docs/BRAND-DESIGN-SYSTEM.md` and approved `assets/brand/facebook-profile.png` & `assets/brand/facebook-cover.png`):

- **Deep Green:** `#1B4332` (`--lv-green`, dark accent `#0D2C1E`, light accent `#2D6A4F`)
- **Light Gold:** `#E8C870` (`--lv-gold`)
- **Warm Cream:** `#F9F6EF` (`--lv-cream`)

**Binding rule:** Never revert to navy (`#14263D`) or invent a new brand identity. Unify `levnytt.se`, Facebook (`LevNytt`), Instagram (`levnytt.se`), Pinterest (`LevNytt`), and LinkedIn (`https://www.linkedin.com/company/115999761/`) strictly to this approved Deep Green & Gold look.

---

## 3. Calculators, Official Videos & Factual Standards (Owner 2027-01-02)

- **No machine-built calculators:** Interactive savings/price calculators (`savings-calculator.js` and calculator forms) and speculative/inaccurate price comparisons are permanently prohibited on `levnytt.se`.
- **Preserve official NeoLife materials:** Always preserve George Gasale's unmodified official NeoLife Value For Money videos (`vfm-homecare-se-subs.mp4`, `vfm-nutrition-se-subs.mp4` with the required external recording-time price notice), official product info (`label.pdf`), official Swedish customer pricelist (`cust_pricelist-se.pdf`), and the three customer options.
- **Permanent source reuse & final QA:** Reuse verified product facts from `research/product-db/neolife-official-resource-registry.json` and `content/products/entities/*/sv.json`; re-verify only when terms, labels, rules, or claims change, conflict, or lack evidence. Multi-format final QA remains mandatory.

---

## 4. Stabilization Period — Option B & Release Gate (Owner 2027-01-02)

LevNytt operates under **Controlled Stabilization Period (Option B)**, superseding the blanket `main`-push ban from 2027-01-01:

- **Technical gate:** `scripts/release-gate.mjs` enforced via `.git/hooks/pre-push` (independent of `olsp-new`; approvals stored read-only in `~/.config/levnytt/release-approvals/`).
- **Allowed without separate Owner approval:**
  - Non-HTML repository maintenance (`docs/`, `scripts/`, `tests/`, `config/`), tests, and operational improvements.
  - Bounded editorial fixes or quality content within the stabilization cap (`< 5` distinct HTML pages per rolling 24h during stabilization; `< 10` in normal operation).
  - Explicitly Owner-approved targeted fixes (2027-01-02 approval covers ONLY: P&P static brand asset replacement, 14 confirmed `<title>` fixes, and calculator/inaccurate-price-comparison removal + 9 link texts — NOT unrelated sitewide changes).
- **Requires explicit Owner approval + impact assessment + rollback commit:**
  - Any unapproved sitewide mass HTML/template/schema/navigation change (`>= 5` HTML pages/24h during stabilization; `>= 10` normal).
  - Strategic files: `_worker.js`, `_redirects`, `_headers`, `_routes.json`, `robots.txt`, `llms.txt`, `assets/fragments/*`, `assets/css/levnytt.css`.
- **Measurable GSC stabilization checkpoints** (tracked in `ops/reports/daily-*.md`):
  - **2027-01-09:** Interim recovery review.
  - **2027-01-14:** Stall decision threshold.
  - **Early B→C exit:** Rolling 3-day average `>= 25` impressions/day OR `>= 15` active pages in GSC.
  - **Target review date:** `2027-01-27`.

---

## 5. Independent Runtime, Google Services & Email

- **Own scheduler & lock:** `levnytt-daily-ops.timer` (`08:00` and `16:00` `Europe/Stockholm`) → `scripts/levnytt-autonomous-ops.mjs`, protected by local flock `ops/.levnytt.operation-lock`. Zero dependency on `pp-ops-status.timer`, `pp-urgent-watch.timer`, `business-operator.operation-lock`, or `/home/Yampales/olsp-new/state/`.
- **Single-writer invariant:** During any parallel verification window, ONLY ONE pipeline may hold active write/send responsibility (`ops/state/runtime-mode.json`).
- **Google services (`pengsamlare@gmail.com`):** Search Console (`sc-domain:levnytt.se`, preserving 100% historical data), Gmail API, and new LevNytt NotebookLM workbooks are centralized under `pengsamlare@gmail.com` with isolated credentials in `~/.config/levnytt/` (`chmod 600`).
  - **Cashbackkollen isolation:** Cashbackkollen reads `label:@refunder` on `pengsamlare@gmail.com` using its own `~/.config/cashbackkollen/` credentials. LevNytt must NEVER delete messages, alter `@refunder` labels, or modify `~/.config/cashbackkollen/`.
- **End-to-end email handling:** Incoming NeoLife Northern Europe events, consumer questions (`hej@levnytt.se`), and GSC/technical notices must lead to real actions and verified receipts in `ops/logs/` and `ops/work-queue.json` (never read-only passive alerting).
- **Shared technical pipes (`0 €` extra cost):** Cloudflare account (`levnytt.se` Pages + D1 `levnytt-cta-events`), Community Builder Social Planner (technical scheduling pipe only for FB/IG/Pinterest — zero P&P branding or CRM mixing), and existing DataForSEO balance (logged separately in `ops/logs/cost-log.json`).
- **Local runtime state (`ops/`):** Excluded from Git and Cloudflare Pages via `.gitignore` so runtime state never leaks publicly or dirties the website repo.

---

## 6. Owner Escalation Boundaries (Exception Gates Only)

Execute authorized tasks end-to-end without routine permission checks. Escalate to Owner ONLY for:
1. New spend, paid subscriptions, ads, or financial commitments (`0 €` extra spend cap).
2. Strategic direction changes or unapproved sitewide website changes.
3. Personal authentication, MFA, OTP, CAPTCHA, or Google/LinkedIn/Cloudflare permission grants.
4. Major external media outreach (explicitly paused until post-independence approval).
5. Permanent destructive deletions (accounts, videos, databases) or unusual legal/contractual obligations.
