#!/usr/bin/env python3
"""
Product Entity Reference & Permanent Factual QA Validator (LevNytt SSOT).

Two distinct modes (never conflating technical validation with factual QA):
1. Reference check (legacy CLI):
       python3 content/products/scripts/validate_product_references.py <article.html>...
2. Permanent Factual QA Gate (SSOT check against verified Swedish label.pdf & SE 09.2026 pricelist):
       python3 content/products/scripts/validate_product_references.py --factual-qa

Outputs separate Content & Factual QA reports to:
  - docs/reports/factual-qa-report.json
  - docs/reports/factual-qa-report.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ENTITIES_DIR = ROOT / "content/products/entities"
PRICES_FILE = ROOT / "content/products/prices.json"
REPORT_JSON = ROOT / "docs/reports/factual-qa-report.json"
REPORT_MD = ROOT / "docs/reports/factual-qa-report.md"

NON_PRODUCT_SLUGS = frozenset((
    "neolife-vetenskap", "neolife-historia", "neolife-kosttillskott",
    "neolife-hallbarhet", "den-fundersamma-mannen", "levnytt-principer",
    "var-metod", "om-oss", "forsknings-faq", "neolife-vitamin-d",
    "neolife-magnesium-complex", "ala-vs-epa-vs-dha",
    "varfor-fiskolja-inte-ar-likvardigt", "karotenoid-tillskott-vs-mat",
    "zeaxantin-immunforsvar-2025", "naringsbrist", "neolife-tre-en-en-cellnaring",
    "neolife-formula-iv", "neolife-pro-vitality", "neolife-omega-3-plus",
    "neolife-carotenoid-complex", "neolife-tre-en-en",
))

VALID_NEOLIFE_SLUG_PREFIXES = frozenset((
    "neolife-vetenskap", "neolife-historia", "neolife-kosttillskott",
    "neolife-hallbarhet", "neolife-vitamin-d", "neolife-magnesium-complex",
    "neolife-omega-3-plus", "neolife-formula-iv", "neolife-pro-vitality",
    "neolife-carotenoid-complex", "neolife-tre-en-en",
    "neolife-tre-en-en-cellnaring", "neolife-acidophilus-plus",
    "neolife-betaguard", "neolife-coq10", "neolife-elevate",
    "neolife-flavonoid-complex", "neolife-chelated-zinc",
    "neolife-upbeet", "neolife-resp-x", "neolife-garlic-allium-complex",
    "neolife-cruciferous-plus", "neolife-botanical-balance",
    "neolife-kalmag-plus-d", "neolife-shake-bar-tea", "neolife-vitamin-e",
    "neolife-fibre-tablets", "neolife-viktkontroll",
    "neolife-affarsmojlighet", "neolife-all-c", "neolife-vita-squares",
    "neolife-all-c-vitamin", "neolife-sport", "neolife-sverige-arlig-genomgang",
))

# Dedicated NeoLife product & pillar pages mapped to their SSOT product codes and mandatory label invariants
PRODUCT_PAGE_CONTRACTS = [
    {"file": "neolife-acidophilus-plus.html", "code": 560, "must": ["1 kapsel", "5 miljarder", "AcidophilusPlus/label.pdf"], "forbid": []},
    {"file": "neolife-all-c.html", "code": 552, "must": ["1 tablett", "50 mg", "AllC/label.pdf"], "forbid": ["1&ndash;2 tuggtabletter", "1-2 tuggtabletter"]},
    {"file": "neolife-betaguard.html", "code": 789, "must": ["3 tabletter", "BetaGuard/label.pdf"], "forbid": ["1-2 tabletter dagligen"]},
    {"file": "neolife-botanical-balance.html", "code": 800, "must": ["4 tabletter", "BotanicalBalance/label.pdf"], "forbid": []},
    {"file": "neolife-carotenoid-complex.html", "code": 566, "must": ["1–3 kapslar", "CarotenoidComplex/label.pdf"], "forbid": []},
    {"file": "neolife-chelated-zinc.html", "code": 830, "must": ["1 tablett", "15 mg", "ChelatedZink/label.pdf"], "forbid": []},
    {"file": "neolife-coq10.html", "code": 930, "must": ["2 kapslar", "100 mg", "CoQ10/label.pdf"], "forbid": []},
    {"file": "neolife-cruciferous-plus.html", "code": 892, "must": ["1 tablett", "3 mg", "CruciferousPlus/label.pdf"], "forbid": []},
    {"file": "neolife-elevate.html", "code": 860, "must": ["1 sticka", "120 mg", "Elevate/label.pdf"], "forbid": []},
    {"file": "neolife-fibre-tablets/index.html", "code": 850, "must": ["4 tabletter", "FibreTablets/label.pdf"], "forbid": []},
    {"file": "neolife-flavonoid-complex.html", "code": 790, "must": ["2 tabletter", "800 mg", "Flavonoid/label.pdf"], "forbid": ["1-2 tabletter dagligen"]},
    {"file": "neolife-formula-iv.html", "code": 576, "must": ["1 kapsel", "FormulaIV/label.pdf"], "forbid": ["2 kapslar dagligen"]},
    {"file": "neolife-garlic-allium-complex.html", "code": 555, "must": ["2 tabletter", "4,2 mg", "GarlicAllium/label.pdf"], "forbid": ["1-2 tabletter dagligen"]},
    {"file": "neolife-kalmag-plus-d.html", "code": 724, "must": ["3 tabletter", "450 mg", "KalMagPlusVitaminD/label.pdf"], "forbid": []},
    {"file": "neolife-magnesium-complex.html", "code": 805, "must": ["2 tabletter", "300 mg", "magnesiumhydroxid", "MagnesiumComplex/label.pdf"], "forbid": ["1-2 tabletter dagligen"]},
    {"file": "neolife-omega-3-plus.html", "code": 929, "must": ["3 kapslar", "460 mg", "480 mg", "koagulation", "SalmonOilPlus/label.pdf"], "forbid": []},
    {"file": "neolife-pro-vitality.html", "code": 942, "must": ["1 dospåse", "Essential Vitamin & Mineral Complex", "9062542", "koagulation", "ProVitalityPlus/label.pdf"], "forbid": ["37% ökning av immunkapacitet", "37% ökning av NK-cellsaktivitet", "Vad är Formula IV?"]},
    {"file": "neolife-resp-x.html", "code": 820, "must": ["1 tablett", "200 mg", "RespX/label.pdf"], "forbid": []},
    {"file": "neolife-sustained-vitamin-c/index.html", "code": 551, "must": ["1 tablett", "200 mg", "VitaminCSustainedRelease/label.pdf"], "forbid": []},
    {"file": "neolife-tre-en-en.html", "code": 927, "must": ["1–3 kapslar", "TreEnEn/label.pdf"], "forbid": []},
    {"file": "neolife-upbeet.html", "code": 840, "must": ["1 sticka", "2 600 mg", "UpBeet/label.pdf"], "forbid": []},
    {"file": "neolife-vegan-d.html", "code": 865, "must": ["1 tablett", "10 µg", "D2", "VeganD/label.pdf"], "forbid": []},
    {"file": "neolife-vita-squares.html", "code": 740, "must": ["3 tuggtabletter", "VitaSquares/label.pdf"], "forbid": []},
    {"file": "neolife-vitamin-e.html", "code": 562, "must": ["1 kapsel", "10 mg", "WheatGermOil/label.pdf"], "forbid": ["1-2 kapslar dagligen"]},
    {"file": "super-10.html", "code": 16, "must": ["CCSJ-43DN-X00F-1WVQ", "H319", "Super10/label.pdf", "data-ln-verified-facts=\"v1\""], "forbid": ["206 kr", "100 % biologiskt nedbrytbar"]},
    {"file": "golden-home-care.html", "code": 21, "must": ["C5DS-W16Q-W00A-K0SA", "H315", "H319", "LDC/label.pdf", "data-ln-verified-facts=\"v1\""], "forbid": ["218 kr", "100 % biologiskt nedbrytbar"]},
    {"file": "personlig-vard.html", "code": 362, "must": ["173386/12/202612080856", "Sodium Laureth Sulfate", "Certificate_COSMOS_2027.pdf", "data-ln-verified-facts=\"v1\""], "forbid": ["20–25 % rabatt"]},
    {"file": "neolife-viktkontroll.html", "code": 915, "must": ["800 mg", "NeoLifeShake/label.pdf", "NeoLifeTea/label.pdf"], "forbid": ["20–25%"]},
    {"file": "neolife-shake-bar-tea.html", "code": 915, "must": ["800 mg", "NeoLifeShake/label.pdf", "NeoLifeTea/label.pdf"], "forbid": ["20–25%"]},
]

# Science / authority pillar pages checked for verified primary PubMed / SAB facts
SCIENCE_PAGE_CONTRACTS = [
    {"file": "neolife-vetenskap.html", "must": ["1976", "2026", "50", "8147336", "9062542", "9477390", "Abbie Smith-Ryan", "Liz Applegate", "Arianna Carughi", "Allmän näringsforskning"], "forbid": ["solurets"]},
    {"file": "neolife-historia.html", "must": ["1958", "1976", "2026", "50", "Arthur Furst"], "forbid": ["solurets"]},
    {"file": "neolife-hallbarhet.html", "must": ["Super10/label.pdf", "gnld-cares.mp4", "tillverkarpublicerad uppskattning", "22 stycken 500 ml"], "forbid": ["Green Gentle Wash", "100 % biologiskt nedbrytbar"]},
    {"file": "content/articles/c-vitamin.html", "must": ["95 mg", "110 mg", "105 mg", "155 mg", "NNR 2023", "Livsmedelsverket"], "forbid": ["40 mg c-vitamin per dag", "40 mg räcker för de flesta"]},
    {"file": "magnesium-for-somn.html", "must": ["Schuster et al., 2025", "PMC12412596"], "forbid": ["Magnesiumglycinat (bisglycinat) anses vara bäst för sömn"]},
    {"file": "magnesiumglycinat-och-somn.html", "must": ["Schuster et al., 2025", "PMC12412596"], "forbid": []},
    {"file": "magnesiumformer-vilken-valja.html", "must": ["Schuster et al., 2025", "PMC12412596"], "forbid": ["gör detta till förstahandsvalet"]},
    {"file": "magnesium-och-stress.html", "must": ["Schuster et al., 2025", "PMC12412596"], "forbid": ["Magnesiumglycinat är förstahandsvalet vid stress"]},
    {"file": "finns-det-billigare-alternativ.html", "must": ["statiska-rakneexempel-koncentrat", "statiska-rakneexempel-medlemskap", "23,82 kr/l", "46,00 kr/l", "3 240 kr"], "forbid": []},
]

FORBIDDEN_PRICING_RE = re.compile(
    r"(spara\s+20|20[–-]25\s*%|21[–-]25\s*%|alltid\s+20\s*%|219\s*kr/mån|220\s*kr/mån|208\s*kr/mån|återförsäljarpris\s+\d|ÅF-pris\s+\d)",
    re.I,
)
VFM_PRICE_NOTICE = "Priserna i videon gäller vid inspelningstillfället."
FORBIDDEN_MEDICAL_RE = re.compile(
    r"\b(botar\s+(?:cancer|sjukdom|diabetes|artros)|läker\s+sjukdom|förebygger\s+cancer|garanterad\s+inkomst)\b",
    re.I,
)
FORBIDDEN_GLITCH_RE = re.compile(r"\bsolurets\b", re.I)


def load_entities():
    entity_by_name = {}
    entity_by_code = {}
    entity_by_slug = {}
    known_names = set()
    known_slugs = set()
    known_codes = set()
    legacy_codes = set()

    for name in sorted(os.listdir(ENTITIES_DIR)):
        path = ENTITIES_DIR / name / "sv.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        entity_by_name[data["product_name"]] = data
        entity_by_code[data["neoLife_code"]] = data
        entity_by_slug[data["slug"]] = data
        known_names.add(data["product_name"])
        known_slugs.add(data["slug"])
        known_codes.add(data["neoLife_code"])
        for lc in data.get("legacy_codes", []):
            legacy_codes.add(lc)
        for alias in data.get("aliases", []):
            known_names.add(alias)
            entity_by_name[alias] = data

    return {
        "by_name": entity_by_name,
        "by_code": entity_by_code,
        "by_slug": entity_by_slug,
        "known_names": known_names,
        "known_slugs": known_slugs,
        "known_codes": known_codes,
        "legacy_codes": legacy_codes,
    }


def check_article(filepath, entity_index):
    content = Path(filepath).read_text(encoding="utf-8")
    warnings = []
    known_slugs = entity_index["known_slugs"]
    known_codes = entity_index["known_codes"]
    legacy_codes = entity_index["legacy_codes"]

    slug_matches = re.findall(r'["\']https?://levnytt\.se/([\w-]+)', content)
    slug_matches += re.findall(r'["\']/([\w-]+)["\']', content)
    all_neolife_slugs = known_slugs | VALID_NEOLIFE_SLUG_PREFIXES

    for slug in sorted(set(slug_matches)):
        slug = slug.rstrip("/")
        if slug in NON_PRODUCT_SLUGS:
            continue
        if slug.startswith("neolife-") and slug not in all_neolife_slugs:
            warnings.append(f"  Unknown neolife- slug '{slug}' — no entity or hub page found")

    for code in re.findall(r"\b(929|576|566|942|927|691|510)\b", content):
        code_int = int(code)
        if code_int not in known_codes and code_int not in legacy_codes:
            warnings.append(f"  NeoLife code {code} found but no matching entity")

    return warnings


def run_factual_qa() -> int:
    entities = load_entities()
    prices_doc = json.loads(PRICES_FILE.read_text(encoding="utf-8"))
    price_by_code = {p["code"]: p for c in prices_doc["categories"] for p in c["products"]}

    failures = []
    verified_pages = []

    # 1. Entity SSOT verification coverage
    ent_total = len(entities["by_code"])
    ent_label_verified = sum(
        1 for e in entities["by_code"].values()
        if (e.get("verified_label_facts") or {}).get("verification_status") == "verified_against_se_label_and_pricelist"
    )
    ent_pricelist_only = sum(
        1 for e in entities["by_code"].values()
        if (e.get("verified_label_facts") or {}).get("verification_status") == "verified_against_pricelist_only"
    )

    # 2. Public data files must never expose distributor wholesale prices or fixed NeoLife discount claims
    public_data_checks = [
        ("content/products/prices.json", ["distributor_price", "savings_pct", "standing_order_packs"]),
        ("content/products/product-data.js", ["savings_pct", "distr:"]),
        ("assets/js/savings-calculator.js", ["DISCOUNT_RATE", "distributor_price", "217.5", "206.25", "524.7"]),
        ("llms.txt", ["219 SEK/month", "21.0-21.5%"]),
    ]
    for rel, banned in public_data_checks:
        txt = (ROOT / rel).read_text(encoding="utf-8")
        for tok in banned:
            if tok in txt:
                failures.append({"file": rel, "category": "PUBLIC_PRICING_SEC_B_21", "detail": f"Forbidden wholesale/discount token '{tok}'"})

    # 3. Dedicated NeoLife product page SSOT contracts (price + dosage + label link + warnings)
    for spec in PRODUCT_PAGE_CONTRACTS:
        rel = spec["file"]
        p = ROOT / rel
        if not p.is_file():
            failures.append({"file": rel, "category": "MISSING_PAGE", "detail": "Contracted product page not found"})
            continue
        txt = p.read_text(encoding="utf-8")
        code = spec["code"]
        pr = price_by_code.get(code)
        page_errs = []

        if pr:
            exp_price = str(pr["customer_price"])
            m_ld = re.search(r'"@type"\s*:\s*"Offer"[^}]*"price"\s*:\s*"?(\d+)"?', txt)
            if m_ld and m_ld.group(1) != exp_price:
                page_errs.append(f"JSON-LD Offer price {m_ld.group(1)} != SSOT customer_price {exp_price}")
            m_cta = re.search(r'ln-product-cta-price">(\d+)\s*kr', txt)
            if m_cta and m_cta.group(1) != exp_price:
                page_errs.append(f"Visible CTA price {m_cta.group(1)} != SSOT customer_price {exp_price}")

        for tok in spec["must"]:
            if tok.lower() not in txt.lower():
                page_errs.append(f"Missing verified SE label fact/warning/link: '{tok}'")
        for tok in spec["forbid"]:
            if tok.lower() in txt.lower():
                page_errs.append(f"Contains refuted/obsolete claim: '{tok}'")

        if page_errs:
            for e in page_errs:
                failures.append({"file": rel, "category": "PRODUCT_LABEL_MISMATCH", "detail": e})
        else:
            verified_pages.append({"file": rel, "tier": "verified_against_se_label_and_pricelist", "code": code})

    # 4. Science & authority pillar contracts
    for spec in SCIENCE_PAGE_CONTRACTS:
        rel = spec["file"]
        p = ROOT / rel
        txt = p.read_text(encoding="utf-8")
        page_errs = []
        for tok in spec["must"]:
            if tok.lower() not in txt.lower():
                page_errs.append(f"Missing verified primary science/SAB token: '{tok}'")
        for tok in spec["forbid"]:
            if tok.lower() in txt.lower():
                page_errs.append(f"Contains prohibited/erroneous token: '{tok}'")
        if page_errs:
            for e in page_errs:
                failures.append({"file": rel, "category": "SCIENCE_FACT_MISMATCH", "detail": e})
        else:
            verified_pages.append({"file": rel, "tier": "verified_against_primary_pubmed_and_sab"})

    # 5. Sitewide sweep across all public HTML for Rulebook §21 pricing leaks, medical claims, translation glitches
    html_files = sorted(
        f for f in ROOT.rglob("*.html")
        if f.relative_to(ROOT).parts[0] not in {".git", "node_modules", "assets", "docs", "research", "tests"}
    )
    verified_set = {v["file"] for v in verified_pages}
    backlog_articles = []
    for f in html_files:
        rel = str(f.relative_to(ROOT))
        txt = f.read_text(encoding="utf-8", errors="ignore")
        if FORBIDDEN_PRICING_RE.search(txt):
            m = FORBIDDEN_PRICING_RE.search(txt)
            failures.append({"file": rel, "category": "PUBLIC_PRICING_SEC_B_21", "detail": f"Matched '{m.group(0)}'"})
        if FORBIDDEN_MEDICAL_RE.search(txt):
            m = FORBIDDEN_MEDICAL_RE.search(txt)
            failures.append({"file": rel, "category": "PROHIBITED_MEDICAL_CLAIM", "detail": f"Matched '{m.group(0)}'"})
        if FORBIDDEN_GLITCH_RE.search(txt):
            failures.append({"file": rel, "category": "TRANSLATION_GLITCH", "detail": "Found 'solurets' (mistranslated 'cellens')"})
        if ("vfm-homecare-se-subs.mp4" in txt or "vfm-nutrition-se-subs.mp4" in txt) and VFM_PRICE_NOTICE not in txt:
            failures.append({"file": rel, "category": "VFM_VIDEO_PRICE_NOTICE", "detail": "Embedded VFM video missing external Swedish recording-time price notice"})
        if rel not in verified_set and not rel.startswith("no/") and rel not in {"404.html", "index.html", "artiklar.html", "om-oss.html", "integritetspolicy.html", "var-metod.html", "levnytt-principer.html", "forsknings-faq.html", "den-fundersamma-mannen.html"}:
            backlog_articles.append(rel)

    report = {
        "schema_version": 1,
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "report_type": "CONTENT_AND_FACTUAL_QA_SEPARATE_FROM_TECHNICAL_VALIDATION",
        "sources_of_truth": {
            "product_labels": "Official Swedish label.pdf files (51 verified Class A/B) synced into content/products/entities/*/sv.json",
            "customer_pricelist": "NeoLife Kundprislista SE 09.2026 (1683SE 09.2026) synced into content/products/prices.json",
            "science_and_sab": "Primary PubMed PMIDs (8147336, 9062542, 9477390, 7867970, 8129302, 21307302), FASEB 2008 22:1094.2, and official NeoLife SAB / university records",
        },
        "entity_verification_coverage": {
            "total_entities": ent_total,
            "verified_against_se_label_and_pricelist": ent_label_verified,
            "verified_against_pricelist_only": ent_pricelist_only,
            "unverified_or_bundle": ent_total - ent_label_verified - ent_pricelist_only,
        },
        "page_verification_coverage": {
            "total_public_html_scanned_for_critical_rules": len(html_files),
            "product_and_science_pages_fact_checked_against_ssot": len(verified_pages),
            "remaining_general_articles_pending_gradual_primary_study_review": len(backlog_articles),
        },
        "passed": len(failures) == 0,
        "failure_count": len(failures),
        "failures": failures,
        "verified_pages": verified_pages,
    }

    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = [
        "# LevNytt — Content & Factual QA Report (Separate from Technical Validation)",
        "",
        f"**Generated:** {report['generated_at']} | **Status:** {'PASSED' if report['passed'] else 'FAILED'} (`{report['failure_count']}` failures)",
        "",
        "> **Governance Separation Rule:** Technical validation (`validate-rebuild.py`, `audit-production-ui.py`, `audit-production-links.py`) verifies HTML/CSS/JSON-LD/link structure ONLY. This report separately verifies factual accuracy against official Swedish product labels, the official SE 09.2026 customer pricelist, EU/SE statutory rules, and primary PubMed records.",
        "",
        "## Verification Coverage Summary",
        f"- **Product Entities (`entities/*/sv.json`):** `{ent_label_verified}/{ent_total}` verified against official Swedish `label.pdf` + `cust_pricelist-se.pdf`; `{ent_pricelist_only}` accessories verified against pricelist.",
        f"- **Product & Science Pages Fact-Checked Against SSOT:** `{len(verified_pages)}` / `{len(PRODUCT_PAGE_CONTRACTS) + len(SCIENCE_PAGE_CONTRACTS)}` contracted pages.",
        f"- **Critical Compliance Sweep (Rulebook §21 pricing, prohibited disease claims, translation glitches):** `{len(html_files)}` public HTML files scanned.",
        f"- **Gradual Remediation Backlog (general nutrition articles not yet line-by-line checked against primary PubMed papers):** `{len(backlog_articles)}` pages (explicitly tracked — never reported as factually verified).",
        "",
    ]
    if failures:
        md.append("## Factual QA Failures")
        for item in failures:
            md.append(f"- **[{item['category']}]** `{item['file']}`: {item['detail']}")
    else:
        md.append("## Factual QA Result\n- **0 factual contract failures** across all contracted product pages, science/history pillars, public pricing files, and critical sitewide rules.")
    REPORT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(json.dumps({
        "report_type": report["report_type"],
        "passed": report["passed"],
        "failure_count": report["failure_count"],
        "entities_label_verified": f"{ent_label_verified}/{ent_total}",
        "pages_ssot_fact_checked": len(verified_pages),
        "general_articles_in_gradual_backlog": len(backlog_articles),
        "failures_preview": failures[:20],
        "report_json": str(REPORT_JSON.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


def main():
    parser = argparse.ArgumentParser(description="LevNytt Product Entity Reference & Permanent Factual QA Validator")
    parser.add_argument("--factual-qa", action="store_true", help="Run permanent source-grounded Factual QA gate across site")
    parser.add_argument("files", nargs="*", help="Article HTML files to validate for product slug/code references")
    args = parser.parse_args()

    if args.factual_qa:
        sys.exit(run_factual_qa())

    if not args.files:
        parser.print_help()
        sys.exit(1)

    entity_index = load_entities()
    all_ok = True
    print(f"Loaded {len(entity_index['by_name'])} product names from {len(os.listdir(ENTITIES_DIR))} entities")
    for filepath in args.files:
        if not os.path.exists(filepath):
            print(f"  SKIP (not found): {filepath}")
            continue
        warnings = check_article(filepath, entity_index)
        if warnings:
            all_ok = False
            print(f"ISSUES: {filepath}")
            for w in warnings:
                print(f"  {w}")
        else:
            print(f"OK: {filepath}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
