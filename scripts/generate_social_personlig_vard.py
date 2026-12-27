#!/usr/bin/env python3
"""
Generate 6 Direction C vertical Pinterest PNG pins (1000x1500) + manifest JSON
for LevNytt's Personlig vard SEO cluster (/sulfatfritt-schampo,
/aloe-vera-gel-hud-ansikte, /ekologisk-hudvard-cosmos-guide, /personlig-vard).

Zero paid AI credits, zero hype, zero em-dashes, 100% grounded in verified INCI
and live levnytt.se facts.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE_DIR = Path('/home/Yampales/levnytt-site')
OUT_DIR = Path('/home/Yampales/profitandprivilege-media/levnytt-social-personlig-vard-2026-12')
BASE_URL = 'https://levnytt.se'

BOARDS = {
    'halsa': ('1151232792188035184', 'LevNytt – Hälsa'),
    'livsstil': ('1151232792187766810', 'Hälsosam Livsstil'),
}


def extract_svg(rel_path: str) -> str:
    txt = (SITE_DIR / rel_path).read_text(encoding='utf-8')
    m = re.search(r'<svg\b[^>]*>.*?</svg>', txt, re.S)
    if not m:
        raise RuntimeError(f'No inline SVG found in {rel_path}')
    return m.group(0)


PINS = [
    {
        'num': 1,
        'idempotencyKey': 'levnytt-pv-2026q4-pin-01-sulfatfritt-schampo-inci',
        'slug': 'sulfatfritt-schampo',
        'file': 'sulfatfritt-schampo.html',
        'kind': 'infographic',
        'board': 'halsa',
        'badge_pill': 'INCI-GUIDE · HÅR',
        'kicker': 'HÅRVÅRD · TENSIDSKALA',
        'card_title': 'Sulfatfritt schampo: SLS vs SLES och milda tensider',
        'takeaway': 'SLS är mest uttorkande. SLES med milda ko-tensider är skonsammare, medan sockertensider (t.ex. Decyl Glucoside) är helt sulfatfria.',
        'source': 'Källa: LevNytt.se · Oberoende INCI-guide',
        'pin_title': 'Sulfatfritt schampo: SLS vs SLES och milda tensider (INCI-guide)',
        'pin_desc': 'Behöver du sulfatfritt schampo? Se skillnaden mellan SLS, SLES och milda tensider i INCI-listan, när torr hårbotten faktiskt gynnas och ärlig kontroll av Nutriance-schampon. Oberoende konsumentguide från LevNytt.se.',
        'keywords': 'sulfatfritt schampo, sls, sles, torr hårbotten, inci, hårvård',
    },
    {
        'num': 2,
        'idempotencyKey': 'levnytt-pv-2026q4-pin-02-aloe-vera-gel-inci',
        'slug': 'aloe-vera-gel-hud-ansikte',
        'file': 'aloe-vera-gel-hud-ansikte.html',
        'kind': 'infographic',
        'board': 'livsstil',
        'badge_pill': 'INCI-GUIDE · HUD',
        'kicker': 'HUDVÅRD · 4 INCI-KONTROLLER',
        'card_title': 'Aloe vera gel: 4 saker att kolla i ingredienslistan',
        'takeaway': 'Aloe Barbadensis först före vatten, 0% Alcohol Denat., 0% parfym och inga gröna färgämnen (CI-nummer) skiljer seriös gel från uttorkande vattengel.',
        'source': 'Källa: LevNytt.se · Faktagranskad INCI-kontroll',
        'pin_title': 'Aloe vera gel: 4 INCI-kontroller före köp (undvik alkohol & parfym)',
        'pin_desc': 'Vad skiljer en bra aloe vera gel från grönfärgad vattengel? Fyra snabba kontroller i ingredienslistan: aloe först före vatten, 0% alcohol denat., 0% parfym och inga färgämnen. Läs hela guiden på LevNytt.se.',
        'keywords': 'aloe vera gel, aloe vera gel ansikte, parfymfri hudvård, inci, torr hud',
    },
    {
        'num': 3,
        'idempotencyKey': 'levnytt-pv-2026q4-pin-03-ekologisk-hudvard-cosmos',
        'slug': 'ekologisk-hudvard-cosmos-guide',
        'file': 'ekologisk-hudvard-cosmos-guide.html',
        'kind': 'infographic',
        'board': 'livsstil',
        'badge_pill': 'CERTIFIERING · EU',
        'kicker': 'HUDVÅRD · COSMOS VS GREENWASHING',
        'card_title': 'Ekologisk och naturlig hudvård: så läser du märkningen',
        'takeaway': 'Ordet "naturlig" är inte lagskyddat i kosmetika. COSMOS Organic (Ecocert) kräver oberoende granskning, tydliga %-andelar och förbud mot silikoner och parabener.',
        'source': 'Källa: LevNytt.se · EU 1223/2009 & COSMOS-standard',
        'pin_title': 'Ekologisk hudvård: COSMOS Organic vs greenwashing (INCI-guide)',
        'pin_desc': 'Ordet "naturlig" är inte lagskyddat i kosmetika. Se skillnaden mellan COSMOS Organic (Ecocert), COSMOS Natural och ocertifierad marknadsföring samt hur du kollar eteriska oljor i INCI-listan.',
        'keywords': 'ekologisk hudvård, naturlig hudvård, cosmos organic, ecocert, vegansk hudvård',
    },
    {
        'num': 4,
        'idempotencyKey': 'levnytt-pv-2026q4-pin-04-personlig-vard-katalog',
        'slug': 'personlig-vard',
        'kind': 'catalog',
        'board': 'halsa',
        'badge_pill': 'KATALOG · SVERIGE',
        'kicker': 'PERSONLIG VÅRD · KOMPLETT ÖVERSIKT',
        'headline': 'Nutriance Organic & Personlig vård: 17 produkter i Sverige',
        'stat_big': '11 + 6 produkter',
        'stat_sub': '11 COSMOS Organic-certifierade ansiktsprodukter (3-stegsrutin) + 6 hår- och kroppsprodukter från 171 till 605 kr.',
        'bullets': [
            'Steg 1-3 för både kombinerad/fet och torr/normal hud (Ecocert COSMOS, 100% vegansk ansiktsserie).',
            'Hår & kropp: Mild & Rich Shampoo, Enriching Conditioner, Body Lotion och parfymfri Aloe Vera Gel (213 kr).',
            'Oberoende konsumentgenomgång med svenska priser, pH-värden och tydlig källkritik på kliniska tester.',
        ],
        'source': 'Källa: LevNytt.se/personlig-vard · Sponsor-ID 41-830928',
        'pin_title': 'Nutriance Organic & Personlig vård: 17 produkter med svenska priser',
        'pin_desc': 'Komplett svensk katalog över 11 COSMOS-certifierade ansiktsprodukter (3-stegsrutin) och 6 hår- och kroppsprodukter inklusive parfymfri Aloe Vera Gel. Oberoende genomgång av priser och kliniska tester.',
        'keywords': 'personlig vård, nutriance organic, ekologisk ansiktsvård, cosmos, aloe vera gel',
    },
    {
        'num': 5,
        'idempotencyKey': 'levnytt-pv-2026q4-pin-05-torr-harbotten-vinter',
        'slug': 'sulfatfritt-schampo',
        'kind': 'qa',
        'board': 'livsstil',
        'badge_pill': 'FAKTA · HÅRBOTTEN',
        'kicker': 'HÅRVÅRD · MYT VS FAKTA',
        'question': 'Torr hårbotten på vintern? Tre INCI-fakta om schampo',
        'bullets': [
            'Alla sulfater är inte likadana: Sodium Lauryl Sulfate (SLS) torkar ut betydligt mer än etoxylerat Sodium Laureth Sulfate (SLES).',
            'En mild sammansättning handlar om hela tensidblandningen (t.ex. Decyl Glucoside + panthenol), inte bara en enskild ingrediens.',
            'Helt sulfatfri rengöring (som Nutriance Organic Cleansing Gel med Decyl Glucoside) använder sockertensider utan SLS/SLES.',
        ],
        'source': 'Faktagranskad guide · LevNytt.se/sulfatfritt-schampo',
        'pin_title': 'Torr hårbotten på vintern? Så läser du tensider i ditt schampo',
        'pin_desc': 'Stramar hårbotten efter dusch? Lär dig skilja på starkt uttorkande SLS (Sodium Lauryl Sulfate), mildare SLES och sulfatfria sockertensider som Decyl Glucoside. Läs hela INCI-guiden på LevNytt.se.',
        'keywords': 'torr hårbotten, sulfatfritt schampo, decyl glucoside, sls, sles, hårvård',
    },
    {
        'num': 6,
        'idempotencyKey': 'levnytt-pv-2026q4-pin-06-aloe-vera-ansikte-forskning',
        'slug': 'aloe-vera-gel-hud-ansikte',
        'kind': 'qa',
        'board': 'halsa',
        'badge_pill': 'EVIDENS · HUDVÅRD',
        'kicker': 'HUDVÅRD · KLINISK ÖVERSIKT',
        'question': 'Aloe vera gel i ansiktet: vad visar forskningen?',
        'bullets': [
            'Kliniska studier stödjer fuktbindande och lugnande effekt vid ytlig torrhet och mild hudirritation (inte mirakelkur).',
            'Aloe gel är främst en fuktbindare (humektant): vid torr vinterhud behövs ofta en mjukgörande kräm ovanpå för att låsa in fukten.',
            'Känslig hud bör välja parfymfri och alkoholfri gel (t.ex. Nutriance Aloe Vera Gel med Aloe först och 0% Alcohol Denat./parfym).',
        ],
        'source': 'Faktagranskad guide · LevNytt.se/aloe-vera-gel-hud-ansikte',
        'pin_title': 'Aloe vera gel i ansiktet: vad forskningen faktiskt visar',
        'pin_desc': 'Fungerar aloe vera gel i ansiktet och efter sol? Evidensbaserad sammanfattning om hudfukt, ytlig irritation, varför parfymfri formulering spelar roll och när du bör lägga kräm ovanpå.',
        'keywords': 'aloe vera gel ansikte, hudbarriär, fuktbindare, parfymfri aloe vera, hudvård',
    },
]


def card_css(width: int = 1000, height: int = 1500) -> str:
    return f"""
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      width: {width}px; height: {height}px; overflow: hidden;
      background: #0E2219;
      font-family: 'Liberation Sans', 'DejaVu Sans', Arial, sans-serif;
      color: #16140F;
      display: flex; align-items: stretch; justify-content: center;
      padding: 28px;
    }}
    .frame {{
      width: 100%; height: 100%;
      background: #F9F6EF;
      border: 2px solid #C9A227;
      border-radius: 18px;
      padding: 62px 58px;
      display: flex; flex-direction: column; justify-content: space-between;
      position: relative;
    }}
    .top-bar {{
      display: flex; justify-content: space-between; align-items: center;
      padding-bottom: 18px; border-bottom: 2px solid #E5DEC9;
    }}
    .brand {{
      display: flex; align-items: center; gap: 14px;
    }}
    .badge {{
      background: #1B4332; color: #E8C870;
      font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace;
      font-weight: 700; font-size: 19px; letter-spacing: 1px;
      padding: 8px 13px; border-radius: 8px;
    }}
    .brand-name {{
      font-family: 'Liberation Serif', Georgia, serif;
      font-size: 27px; font-weight: 700; color: #1B4332;
    }}
    .brand-sub {{
      font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace;
      font-size: 13px; letter-spacing: 1.5px; color: #6B6350; text-transform: uppercase;
    }}
    .day-pill {{
      font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace;
      font-size: 14px; font-weight: 700; letter-spacing: 1.3px;
      color: #8A5A0B; background: #EFE7D2; padding: 7px 14px; border-radius: 999px;
      text-transform: uppercase;
    }}
    .kicker {{
      font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace;
      font-size: 15px; font-weight: 700; letter-spacing: 2px;
      color: #8A5A0B; text-transform: uppercase; margin-bottom: 14px;
    }}
    h1 {{
      font-family: 'Liberation Serif', Georgia, serif;
      font-size: 48px; line-height: 1.15; font-weight: 700;
      color: #0D2C1E; margin-bottom: 24px;
    }}
    .svg-box {{
      background: #F4EFE4; border: 1.5px solid #D9CFB5; border-radius: 12px;
      padding: 18px; margin: 10px 0 24px;
      display: flex; align-items: center; justify-content: center;
    }}
    .svg-box svg {{ width: 100%; height: auto; max-height: 580px; display: block; }}
    .takeaway {{
      background: #EEF3EC; border-left: 5px solid #1B4332; border-radius: 8px;
      padding: 22px 24px; font-size: 25px; line-height: 1.45; color: #1A241E;
    }}
    .stat-hero {{
      background: #1B4332; color: #F9F6EF; border-radius: 14px;
      padding: 34px 32px; margin: 8px 0 24px;
      border-bottom: 5px solid #C9A227;
    }}
    .stat-big {{
      font-family: 'Liberation Serif', Georgia, serif;
      font-size: 66px; font-weight: 700; color: #E8C870; line-height: 1.08;
      margin-bottom: 12px;
    }}
    .stat-sub {{
      font-size: 23px; line-height: 1.42; color: #ECE6D6;
    }}
    ul.bullets {{
      list-style: none; display: flex; flex-direction: column; gap: 20px;
      margin: 10px 0 18px;
    }}
    ul.bullets li {{
      background: #FFFFFF; border: 1px solid #E3DBC6; border-left: 5px solid #C9A227;
      border-radius: 10px; padding: 22px 24px;
      font-size: 24px; line-height: 1.42; color: #1F1D18;
    }}
    .footer {{
      padding-top: 16px; border-top: 2px solid #E5DEC9;
      display: flex; justify-content: space-between; align-items: center; gap: 16px;
    }}
    .source {{
      font-size: 16px; color: #5E5645; line-height: 1.3;
    }}
    .url-tag {{
      font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace;
      font-size: 16px; font-weight: 700; color: #1B4332;
      background: #EFE7D2; padding: 8px 14px; border-radius: 8px;
      white-space: nowrap;
    }}
    """


def render_card_html(item: dict) -> str:
    css = card_css(1000, 1500)
    kind = item['kind']
    if kind == 'infographic':
        middle = (
            f'<div class="kicker">{html.escape(item["kicker"])}</div>'
            f'<h1>{html.escape(item["card_title"])}</h1>'
            f'<div class="svg-box">{item["svg"]}</div>'
            f'<div class="takeaway">{html.escape(item["takeaway"])}</div>'
        )
    elif kind == 'qa':
        lis = ''.join(f'<li>{html.escape(b)}</li>' for b in item['bullets'])
        middle = (
            f'<div class="kicker">{html.escape(item["kicker"])}</div>'
            f'<h1>{html.escape(item["question"])}</h1>'
            f'<ul class="bullets">{lis}</ul>'
        )
    else:
        lis = ''.join(f'<li>{html.escape(b)}</li>' for b in item['bullets'])
        middle = (
            f'<div class="kicker">{html.escape(item["kicker"])}</div>'
            f'<h1>{html.escape(item["headline"])}</h1>'
            f'<div class="stat-hero">'
            f'<div class="stat-big">{html.escape(item["stat_big"])}</div>'
            f'<div class="stat-sub">{html.escape(item["stat_sub"])}</div>'
            f'</div>'
            f'<ul class="bullets">{lis}</ul>'
        )

    return f"""<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><style>{css}</style></head>
<body>
  <div class="frame">
    <div class="top-bar">
      <div class="brand">
        <div class="badge">LN</div>
        <div>
          <div class="brand-name">LevNytt.se</div>
          <div class="brand-sub">Förstå först · Bestäm sedan</div>
        </div>
      </div>
      <div class="day-pill">{html.escape(item["badge_pill"])}</div>
    </div>
    <main>{middle}</main>
    <div class="footer">
      <div class="source">{html.escape(item["source"])}</div>
      <div class="url-tag">levnytt.se</div>
    </div>
  </div>
</body></html>"""


def main():
    pin_dir = OUT_DIR / 'pinterest'
    pin_dir.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env['XDG_CONFIG_HOME'] = '/tmp/ln-chrome-cfg'
    env['XDG_CACHE_HOME'] = '/tmp/ln-chrome-cache'
    env['HOME'] = '/tmp'
    Path('/tmp/ln-chrome-cfg').mkdir(parents=True, exist_ok=True)
    Path('/tmp/ln-chrome-cache').mkdir(parents=True, exist_ok=True)

    manifest_items = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path='/usr/bin/google-chrome',
            headless=True,
            env=env,
            args=['--disable-crash-reporter', '--no-sandbox'],
        )
        page = browser.new_page(viewport={'width': 1000, 'height': 1500})
        try:
            for raw in PINS:
                item = dict(raw)
                assert '—' not in item['pin_title'], f'Em-dash in title {item["num"]}'
                assert '—' not in item['pin_desc'], f'Em-dash in desc {item["num"]}'
                if item['kind'] == 'infographic':
                    item['svg'] = extract_svg(item['file'])
                num = item['num']
                img_rel = f'pinterest/pin-{num:02d}-{item["slug"]}.png'
                img_path = OUT_DIR / img_rel
                page.set_content(render_card_html(item), wait_until='load')
                page.screenshot(path=str(img_path), type='png')
                board_id, board_name = BOARDS[item['board']]
                url = (
                    f'{BASE_URL}/{item["slug"]}'
                    f'?utm_source=pinterest&utm_medium=social'
                    f'&utm_campaign=levnytt-personlig-vard-2026q4'
                    f'&utm_content=pin-{num:02d}'
                )
                manifest_items.append({
                    'num': num,
                    'idempotencyKey': item['idempotencyKey'],
                    'slug': item['slug'],
                    'kind': item['kind'],
                    'boardId': board_id,
                    'boardName': board_name,
                    'title': item['pin_title'][:100],
                    'description': item['pin_desc'][:500],
                    'link': url,
                    'keywords': item['keywords'],
                    'imageFile': img_rel,
                    'remoteName': f'levnytt-pv-pin-{num:02d}-{item["slug"]}.png',
                })
        finally:
            browser.close()

    manifest_path = OUT_DIR / 'pinterest-queue-personlig-vard.json'
    manifest_path.write_text(
        json.dumps(
            {
                'generatedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
                'site': BASE_URL,
                'campaign': 'levnytt-personlig-vard-2026q4',
                'language': 'sv-SE',
                'totalPins': len(manifest_items),
                'pins': manifest_items,
            },
            ensure_ascii=False,
            indent=2,
        )
        + '\n',
        encoding='utf-8',
    )
    print(json.dumps({
        'outDir': str(OUT_DIR),
        'pinsGenerated': len(manifest_items),
        'manifest': str(manifest_path),
        'files': [str(OUT_DIR / x['imageFile']) for x in manifest_items],
    }, indent=2))


if __name__ == '__main__':
    raise SystemExit('Legacy generic fact-card production retired by Owner 27 Dec. Run levnytt_official_continuous.py --source-topic TOPIC, use suitable official A/B assets unchanged or the approved NotebookLM/original workflow under the editorial standard. Existing approved assets remain available.')
    main()
