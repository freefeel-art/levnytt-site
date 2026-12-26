# LevNytt — Content & Factual QA Report (Separate from Technical Validation)

**Generated:** 2026-12-26T20:23:29+00:00 | **Status:** PASSED (`0` failures)

> **Governance Separation Rule:** Technical validation (`validate-rebuild.py`, `audit-production-ui.py`, `audit-production-links.py`) verifies HTML/CSS/JSON-LD/link structure ONLY. This report separately verifies factual accuracy against official Swedish product labels, the official SE 09.2026 customer pricelist, EU/SE statutory rules, and primary PubMed records.

## Verification Coverage Summary
- **Product Entities (`entities/*/sv.json`):** `53/70` verified against official Swedish `label.pdf` + `cust_pricelist-se.pdf`; `15` accessories verified against pricelist.
- **Product & Science Pages Fact-Checked Against SSOT:** `32` / `32` contracted pages.
- **Critical Compliance Sweep (Rulebook §21 pricing, prohibited disease claims, translation glitches):** `191` public HTML files scanned.
- **Gradual Remediation Backlog (general nutrition articles not yet line-by-line checked against primary PubMed papers):** `150` pages (explicitly tracked — never reported as factually verified).

## Factual QA Result
- **0 factual contract failures** across all contracted product pages, science/history pillars, public pricing files, and critical sitewide rules.
