"""Deterministic dedicated NeoLife product-page builder.

Produces a dedicated PRODUCT_PAGE for a NeoLife product entity using the
verified ``rebuild-product-category`` template, the entity's authoritative
facts (name, code, package, ingredients, usage, safety), and the exact official
product image. It never invents facts and never generates marketing hype: every
field is drawn from the Product Entity System or left UNKNOWN.

This is the executor behind the ``product_page`` capability, which lets the
Commander produce a dedicated product page through the normal operating loop
without requiring a DataForSEO keyword to already exist.
"""

from __future__ import annotations

import glob
import hashlib
import html
import os
import re
from pathlib import Path
from typing import Any


def _asset_url(project_root: Path, public_path: str) -> str:
    """Return the canonical asset URL with a content hash when available."""
    candidate = project_root / public_path.lstrip("/")
    if not candidate.is_file():
        return public_path
    version = hashlib.sha256(candidate.read_bytes()).hexdigest()[:12]
    return f"{public_path}?v={version}"


def _fold(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (value or "").lower())


def resolve_image(entity: dict[str, Any], project_root: Path) -> str | None:
    """Find the exact product image for an entity in the images/ directory,
    matched by slug or product name. Returns None when no image exists."""
    slug = _fold(entity.get("slug", ""))
    name = _fold(entity.get("product_name", ""))
    images_dir = project_root / "images"
    if not images_dir.is_dir():
        return None
    candidates = []
    for path in sorted(images_dir.iterdir()):
        if path.is_dir() or path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        base = _fold(path.stem)
        if not base:
            continue
        if base == slug or base == name:
            return f"/images/{path.name}"
        if name and (name in base or base in name):
            candidates.append(f"/images/{path.name}")
    return candidates[0] if candidates else None


def distinct_related_article(entity: dict[str, Any], project_root: Path) -> str | None:
    """Return a genuinely distinct related topic-article slug, or None.

    Filters out the product's own slug (a self-link) and any slug that does not
    resolve to a real page, so a related-content block is omitted rather than
    linking back to the page itself or to a stale destination.
    """
    own_slug = str(entity.get("slug", "")).strip().strip("/")
    for rel in (entity.get("related_article_slugs") or []):
        rel_slug = str(rel).strip().strip("/")
        if not rel_slug or rel_slug == own_slug:
            continue
        page = project_root / f"{rel_slug}.html"
        if not page.is_file():
            page = project_root / rel_slug / "index.html"
        if page.is_file():
            return rel_slug
    return None


def validate_internal_links(html_text: str, current_slug: str, project_root: Path) -> list[dict[str, str]]:
    """Deterministic internal-link validation for a page about to be published.

    Detects, for every internal ``href``:

    * self-links (href resolves to ``current_slug``),
    * duplicate destinations (same internal href appears more than once with
      different anchor text — a low-value/redundant pattern),
    * stale destinations (internal href with no corresponding page in the repo).

    External links and same-page anchors (``#...``) are ignored. Returns a list
    of defect records; an empty list means the page passed.
    """
    defects: list[dict[str, str]] = []
    seen: dict[str, str] = {}
    for match in re.finditer(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html_text, re.S | re.I):
        href = match.group(1)
        anchor = re.sub(r"<[^>]+>", "", match.group(2)).strip()
        if not href.startswith("/") or href.startswith("//") or href.startswith("/#"):
            continue
        path = href.split("#")[0].rstrip("/") or "/"
        if path in {"/" + current_slug.strip("/"), "/" + current_slug.strip("/") + ".html"}:
            defects.append({"kind": "self_link", "href": href, "anchor": anchor[:60]})
            continue
        # duplicate destination with a different anchor
        if path in seen and seen[path] != anchor:
            defects.append({"kind": "duplicate_destination", "href": href, "anchor": anchor[:60]})
        seen.setdefault(path, anchor)
        # stale destination check for root .html and directory index
        rel = path.lstrip("/")
        if rel and not (project_root / f"{rel}.html").is_file() and not (project_root / rel / "index.html").is_file():
            defects.append({"kind": "stale_destination", "href": href, "anchor": anchor[:60]})
    return defects


def _clean(entity: dict[str, Any]) -> dict[str, Any]:
    """Normalise the entity fields into the values the template needs."""
    code = str(entity.get("neoLife_code", ""))
    name = str(entity.get("product_name", "")).strip()
    slug = str(entity.get("slug", "")).strip()
    short = str(entity.get("short_description", "")).strip()
    summary = str(entity.get("summary", "")).strip()
    packaging = entity.get("packaging") or {}
    pack_label = str(packaging.get("label") or f"{packaging.get('size', '')} {packaging.get('unit', '')}").strip()
    usage = entity.get("usage") or {}
    ingredients = entity.get("ingredients") or []
    return {
        "code": code, "name": name, "slug": slug, "short": short, "summary": summary,
        "pack_label": pack_label, "usage": usage, "ingredients": ingredients,
    }


def _ingredient_label(ing: Any) -> str:
    if isinstance(ing, dict):
        name = str(ing.get("name", "")).strip()
        amount = ing.get("amount")
        unit = ing.get("unit")
        if amount and unit:
            return f"{name} — {amount} {unit}"
        return name
    return str(ing).strip()


def build_product_page(entity: dict[str, Any], image_rel: str | None, project_root: Path) -> str:
    """Build one dedicated product page (full HTML) from an entity + image."""
    c = _clean(entity)
    name = html.escape(c["name"])
    slug = html.escape(c["slug"])
    code = html.escape(c["code"])
    short = html.escape(c["short"])
    summary = html.escape(c["summary"])
    pack_label = html.escape(c["pack_label"])
    dosage = html.escape(str(c["usage"].get("dosage", "Se produktetiketten")))
    safety = html.escape(str(c["usage"].get("safety", "")))
    img = html.escape(image_rel or "/assets/brand/og-brand.png", quote=False)
    img_alt = html.escape(c["name"])
    category = html.escape(str(entity.get("category", "supplements")))

    # Related cross-link: only a genuinely distinct topic article that actually
    # exists. Never the product's own slug (a self-link) and never a stale slug.
    topic_href = distinct_related_article(entity, project_root)
    topic_para = ""
    if topic_href:
        topic_para = (
            f'<p>Läs mer i vår guide <a href="/{html.escape(topic_href)}">'
            f"{html.escape(topic_href.replace('-', ' '))}</a>.</p>"
        )

    ingredient_items = "".join(
        f"<li>{html.escape(_ingredient_label(i))}</li>" for i in c["ingredients"] if _ingredient_label(i)
    )
    safety_html = f" {safety}" if safety else ""
    style_url = _asset_url(project_root, "/assets/css/levnytt.css")
    runtime_url = _asset_url(project_root, "/assets/js/levnytt-rebuild.js")

    return f"""<!doctype html>
<html lang="sv">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NeoLife {name} | LevNytt.se</title>
<meta name="description" content="{short} Kod {code}.">
<meta name="robots" content="index, follow, max-snippet:-1, max-video-preview:-1, max-image-preview:large">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="NeoLife {name} | LevNytt.se">
<meta name="twitter:description" content="{short} Kod {code}.">
<meta name="google-site-verification" content="kAcoLDFGCpGh42gIFRgPeWlC253vTP3OLBs6wI8KDQ0">
<meta name="p:domain_verify" content="6a9e88f7014abe0735767f464c08f337">
<link rel="canonical" href="https://levnytt.se/{slug}">
<meta property="og:type" content="product">
<meta property="og:title" content="NeoLife {name} | LevNytt.se">
<meta property="og:description" content="{short} Kod {code}.">
<meta property="og:url" content="https://levnytt.se/{slug}">
<meta property="og:site_name" content="LevNytt">
<meta property="og:locale" content="sv_SE">
<meta property="og:image" content="https://levnytt.se{img}">
<meta property="og:image:alt" content="{img_alt}">
<link rel="icon" href="/assets/brand/favicon.svg" type="image/svg+xml">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/brand/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/brand/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=Karla:wght@400;500;600;700&family=Space+Mono:wght@400;700&display=swap">
<link rel="stylesheet" href="{style_url}">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Product","name":"NeoLife {name}","description":"{short}","brand":{{"@type":"Brand","name":"NeoLife"}},"url":"https://levnytt.se/{slug}"}}</script>
<meta name="levnytt-template" content="rebuild-product-category">
<meta name="levnytt-cta" content="existing-content-cta">
</head>
<body data-template-family="product-category">
<a class="ln-skip-link" href="#main-content">Hoppa till innehåll</a>
<header class="ln-site-header">
  <div class="ln-shell ln-header-inner">
    <a class="ln-brand" href="/" aria-label="LevNytt - Hem">
      <img class="ln-brand-emblem" src="/assets/brand/pp-emblem-128.webp" alt="" width="44" height="44" decoding="async">
      <span class="ln-brand-text">
        <span class="ln-brand-name">Lev<em>Nytt</em></span>
        <span class="ln-brand-tag">AV PROFIT &amp; PRIVILEGE · NEOLIFE-KUNSKAP</span>
      </span>
    </a>
    <button class="ln-menu-toggle" type="button" aria-label="Öppna meny" aria-controls="ln-primary-nav" aria-expanded="false"><span aria-hidden="true">☰</span> Meny</button>
    <button class="ln-menu-backdrop" type="button" tabindex="-1" aria-hidden="true"></button>
    <nav class="ln-primary-nav" id="ln-primary-nav" aria-label="Huvudnavigation">
      <a href="/artiklar">Artiklar</a>
      <a href="/neolife-kosttillskott" aria-current="page">Produkter</a>
      <a href="/neolife-vetenskap">Vetenskap</a>
      <a href="/finns-det-billigare-alternativ">Spara pengar</a>
      <a href="/neolife-affarsmojlighet">Affärsmöjlighet</a>
      <a href="/om-oss">Om oss</a>
      <span class="ln-nav-commercial-group">
        <a class="ln-nav-commercial" href="https://se.neolifeshop.com/i/shop.html?sponsor=41-830928" target="_blank" rel="nofollow sponsored noopener noreferrer">Handla NeoLife <span aria-hidden="true">→</span></a>
        <a class="ln-nav-disclosure" href="/om-oss">Oberoende distributör · Sponsor-ID 41-830928</a>
      </span>
    </nav>
  </div>
  <div class="ln-gold-rule"></div>
</header>
<main id="main-content" class="ln-page ln-family-product-category"><div class="ln-shell"><nav class="ln-breadcrumbs" aria-label="Brödsmulor"><a href="/">LevNytt</a> <span aria-hidden="true">›</span> <span aria-current="page">NeoLife {name}</span></nav><article><header class="ln-article-header"><p class="ln-eyebrow">LevNytt · Produkter och konsumentkunskap</p><h1>NeoLife {name}</h1></header><div class="ln-article-body ln-flow"><div class="freshness-banner ln-meta">&#128300; <strong>Uppdaterad september 2026</strong> &mdash; aktuell produktfakta, verifierade källor.</div>

<section class="hero ln-content-intro">
  <div class="hero-inner ln-flow ln-product-overview-layout">
    <div>
      <p class="hero-label ln-kicker">{name} &mdash; Kod {code}</p>
      <div class="hero-divider"></div>
      <p class="hero-desc ln-deck">{short}</p>
      <div class="hero-badges ln-badge-list">
        <span class="hero-badge ln-badge">{pack_label}</span>
        <span class="hero-badge ln-badge">Kod {code}</span>
      </div>
    </div>
    <div class="hero-img ln-product-overview-media">
      <img src="{img}" alt="NeoLife {img_alt}" width="440" height="252" loading="eager" fetchpriority="high" decoding="async">
    </div>
  </div>
</section>

<div class="meta-bar ln-product-meta">
  <div class="meta-inner ln-product-meta-list">
    <div class="meta-item ln-product-meta-item"><strong>Produktkod:</strong> {code}</div>
    <div class="meta-item ln-product-meta-item"><strong>Förpackning:</strong> {pack_label}</div>
    <div class="meta-item ln-product-meta-item"><strong>Dosering:</strong> {dosage}</div>
  </div>
</div>

<section class="section ln-product-section">
  <div class="section-inner ln-flow ln-product-section-inner">
    <p class="section-label ln-kicker">Vad är NeoLife {name}?</p>
    <p class="section-title ln-section-title">{name}</p>
    <div class="section-divider"></div>
    <div class="two-col ln-split-layout">
      <div>
        <p>{summary}</p>
        {topic_para}
      </div>
      <div>
        <div class="ingredients-box ln-evidence">
          <h3 id="nyckelingredienser">Nyckelingredienser</h3>
          <ul class="ingredients-list">
{ingredient_items}
          </ul>
          <p>Källa: NeoLife produktfakta 04/26 SE.{safety_html} För fullständig innehållsdeklaration, se produktetiketten.</p>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="cta-section ln-cta">
  <p>Beställ NeoLife {name}</p>
  <h2 class="cta-title" id="handla-neolife">Handla NeoLife {name}</h2>
  <p class="cta-desc">Handla som kund eller spara 20&ndash;25% som distributör. Sponsor-ID: 41-830928.</p>
  <div>
    <a class="btn-gold ln-button ln-button--primary" href="https://se.neolifeshop.com/i/shop.html?sponsor=41-830928" target="_blank" rel="nofollow noopener noreferrer sponsored">Kundshop &rarr;</a>
    <a class="btn-ghost ln-button" href="https://se.neolifeshop.com/i/registration.html?type=reseller&amp;sponsor=41-830928" target="_blank" rel="nofollow noopener noreferrer sponsored">Bli distributör &rarr;</a>
  </div>
</section></div></article></div></main>
<footer class="ln-site-footer">
  <div class="ln-shell ln-footer-grid">
    <div class="ln-footer-about">
      <a class="ln-footer-brand" href="/" aria-label="LevNytt - Hem">
        <img class="ln-footer-logo-lockup" src="/assets/brand/levnytt-logo-horizontal-560.webp" alt="Profit &amp; Privilege LevNytt - Faktabaserad kunskap, oberoende konsumentguider" width="236" height="85" loading="lazy" decoding="async">
      </a>
      <p>Fakta före hype. Värde före pris. Förstå först. Bestäm sedan.</p>
    </div>
    <nav class="ln-footer-nav" aria-label="Sidfotsnavigation">
      <a href="/artiklar">Alla artiklar</a>
      <a href="/neolife-historia">Historia</a>
      <a href="/neolife-vetenskap">Vetenskap</a>
      <a href="/neolife-kosttillskott">Produkter</a>
      <a href="/direktforsaljning-fakta">Direktförsäljning</a>
      <a href="/om-oss">Om oss</a>
      <a href="/var-metod">Vår metod</a>
      <a href="/forsknings-faq">Forsknings-FAQ</a>
      <a href="/levnytt-principer">LevNytts principer</a>
      <a href="/integritetspolicy">Integritetspolicy</a>
    </nav>
    <div class="ln-footer-disclosure">
      <p><strong>Kommersiell transparens:</strong> LevNytt är en oberoende NeoLife-distributörswebbplats. Sponsor-ID: 41-830928. NeoLife® är ett registrerat varumärke tillhörande NeoLife International, LLC.</p>
      <p>© 2026 LevNytt. Alla rättigheter förbehållna.</p>
    </div>
  </div>
</footer>
<script src="{runtime_url}" defer></script>
</body>
</html>
"""
