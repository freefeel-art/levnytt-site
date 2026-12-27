#!/usr/bin/env python3
"""
Generate 6-post Swedish boost social pack (12 Direction C PNG cards:
6 x 1080x1080 Facebook + 6 x 1000x1500 Pinterest) from the 6 newest
high-demand levnytt.se articles (Dec 24, 2026).

Scheduled in non-overlapping evening slots (17:30 CET FB / 19:00 CET Pinterest)
every second day from 2026-12-27 through 2027-01-06.
Zero paid AI credits, zero hype, zero em-dashes, 100% grounded in levnytt.se.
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
OUT_DIR = Path('/home/Yampales/profitandprivilege-media/levnytt-social-boost-2026-12')
BASE_URL = 'https://levnytt.se'

BOARDS = {
    'vetenskap': ('1151232792187766808', 'Vetenskap & Näring'),
    'halsa': ('1151232792188035184', 'LevNytt – Hälsa'),
    'livsstil': ('1151232792187766810', 'Hälsosam Livsstil'),
    'stadning': ('1151232792187766803', 'Hållbar Städning'),
    'kosttillskott': ('1151232792187766770', 'NeoLife Kosttillskott'),
    'historia': ('1151232792188035184', 'LevNytt – Hälsa'),  # fallback unused
    'neolife_historia': ('1151232792187766813', 'NeoLife Historia'),
}

ITEMS = [
    {
        'slot': 1,
        'date': '2026-12-27',
        'slug': 'lonar-sig-525-kr-registrering-neolife',
        'file': 'lonar-sig-525-kr-registrering-neolife.html',
        'board': 'neolife_historia',
        'kicker': '30 ÅRS PERSPEKTIV · KUND VS 525 KR',
        'card_title': 'Lönar sig 525 kr registrering - eller är vanlig kund bättre?',
        'takeaway': 'Vid enstaka köp är vanligt kundkonto (0 kr avgift, 60 kr frakt) enklast. Vid regelbundna köp ger 525 kr år 1 fri frakt på Stående order, 0 kr säljkrav och en öppen dörr om du själv vill.',
        'source': 'Källa: LevNytt.se · NeoLife SE kundprislista & villkor 09.2026',
        'fb_caption': (
            'Efter 30 år i branschen kan man säga det rakt ut: nätverksmarknadsföring är en av de mest missförstådda '
            '(och ofta också sämst utförda) affärsmodellerna som finns.\n\n'
            'Många tvekar kring NeoLifes registreringsavgift på 525 kr år 1 för att de tror att det medför säljkrav, lager eller månadstvång. '
            'Fakta enligt de svenska villkoren:\n'
            '- Enstaka köp? Handla som vanlig kund (0 kr årsavgift, 60 kr DHL-frakt, 100 % nöjd-kund-returrätt).\n'
            '- Regelbundna köp? Registrering kostar 525 kr år 1 (förnyelse 500 kr/år), ger fri frakt på Stående order, tillgång till återförsäljarprislistan i inloggat läge och 0 kr i försäljnings- eller köpkrav.\n'
            '- Samtidigt öppnar det dörren till helt nya möjligheter om och när du själv vill, med 30 dagars ångerrätt.\n\n'
            'Läs hela genomgången med verifierade svenska villkor:\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928). Inga inkomstlöften. Förstå först, bestäm sedan.'
        ),
        'pin_title': '525 kr NeoLife registrering vs vanlig kund: ärlig genomgång',
        'pin_desc': 'Efter 30 år i branschen: svenska villkor (09.2026) för 525 kr registrering vs vanlig kund. Kundvillkor, frakt, ångerrätt och 0 kr säljkrav.',
    },
    {
        'slot': 2,
        'date': '2026-12-29',
        'slug': 'kreatin-for-kvinnor',
        'file': 'kreatin-for-kvinnor.html',
        'board': 'livsstil',
        'kicker': 'EVIDENS · KREATIN FÖR KVINNOR',
        'card_title': 'Kreatin för kvinnor: effekt, viktuppgång och dosering',
        'takeaway': 'Kvinnor har i genomsnitt lägre naturliga kreatindepåer. 3-5 g kreatinmonohydrat/dag stödjer styrka och kognition; eventuell viktökning på 0,5-1,5 kg är vätska i musklerna, inte fett.',
        'source': 'Källa: LevNytt.se · Smith-Ryan et al. / ISSN',
        'fb_caption': (
            'Många kvinnor undviker kreatin av rädsla för att "gå upp i vikt" eller bli svullna.\n\n'
            'Vad visar forskningen egentligen?\n'
            '- Kvinnor har i snitt 70-80 % av mäns naturliga kreatindepåer i musklerna.\n'
            '- En eventuell viktökning på 0,5-1,5 kg i början beror på att muskelcellerna binder mer vatten (intracellulärt), inte kroppsfett.\n'
            '- Standarddos är 3-5 g vanligt kreatinmonohydrat per dag, utan någon nödvändig laddningsfas.\n\n'
            'Läs hela den evidensbaserade guiden om kreatin för kvinnor:\n{url}\n\n'
            'Faktabaserad konsumentguide från LevNytt.se. Ersätter inte medicinsk rådgivning.'
        ),
        'pin_title': 'Kreatin för kvinnor: effekt, viktuppgång och rätt dosering',
        'pin_desc': 'Evidensbaserad svensk guide om kreatinmonohydrat för kvinnor: styrka, kognition, klimakteriet, vätska vs fett och enkel dosering 3-5 g/dag.',
    },
    {
        'slot': 3,
        'date': '2026-12-31',
        'slug': 'd-vitamin-och-k2',
        'file': 'd-vitamin-och-k2.html',
        'board': 'vetenskap',
        'kicker': 'KALCIUMBALANS · D-VITAMIN & K2',
        'card_title': 'D-vitamin och K2: behöver man ta dem tillsammans?',
        'takeaway': 'D-vitamin ökar kalciumupptaget i tarmen medan K2 aktiverar proteiner (osteokalcin och MGP) som styr kalcium till skelettet. Obs: kontrollera alltid K2 med läkare vid blodförtunnande (Waran).',
        'source': 'Källa: LevNytt.se · EFSA & Livsmedelsverket',
        'fb_caption': (
            'Behöver man verkligen ta vitamin K2 tillsammans med sitt D-vitamin under svenska vintermånader?\n\n'
            'Så hänger de ihop i kroppen:\n'
            '- D-vitamin hjälper tarmen att ta upp kalcium.\n'
            '- Vitamin K2 (främst MK-7) aktiverar proteinerna osteokalcin och MGP som hjälper kroppen att binda kalcium i skelettet.\n'
            '- Vid normala D-vitamindoser räcker ofta kosten (lagrad ost, ägg, fermenterad mat), men vid högre doser är kombinationen vanlig.\n'
            '- Viktigt undantag: tar du blodförtunnande läkemedel som Waran ska du alltid rådgöra med läkare innan K-vitamintillskott.\n\n'
            'Läs hela guiden om D-vitamin och K2:\n{url}\n\n'
            'Faktabaserad konsumentguide från LevNytt.se. Ersätter inte medicinsk rådgivning.'
        ),
        'pin_title': 'D-vitamin och K2: behöver man ta dem tillsammans?',
        'pin_desc': 'Så samverkar D-vitamin och K2 (MK-7) kring kalcium och skelett, vad kosten ger och när du ska undvika K2-tillskott (t.ex. Waran).',
    },
    {
        'slot': 4,
        'date': '2027-01-02',
        'slug': 'kreatin-biverkningar-haravfall-njurar',
        'file': 'kreatin-biverkningar-haravfall-njurar.html',
        'board': 'vetenskap',
        'kicker': 'FAKTAKOLL · KREATIN BIVERKNINGAR',
        'card_title': 'Kreatin biverkningar: håravfall, njurar och blodprov',
        'takeaway': 'Håravfallsmyten bygger på en enda liten rugby-studie från 2009 utan uppmätt håravfall. Kreatin skadar inte friska njurar, men kan höja kreatinin på blodprov och ge falskt utslag om man inte nämner tillskottet.',
        'source': 'Källa: LevNytt.se · ISSN Position Stand',
        'fb_caption': (
            'Tre frågor om kreatin dyker upp om och om igen på svenska forum: håravfall, njurskada och blodprov på vårdcentralen.\n\n'
            'Det här visar den samlade forskningen:\n'
            '1. Håravfall: Myten kommer från en liten studie på 20 rugbyspelare (2009) som aldrig mätte håravfall och inte har replikerats.\n'
            '2. Njurar: 3-5 g/dag har i decennier av studier inte visat njurskada hos friska personer.\n'
            '3. Blodprov: Kreatin bryts ner till kreatinin, vilket kan ge ett falskt förhöjt kreatininvärde (och lägre beräknat eGFR). Nämn alltid tillskottet för läkaren eller mät Cystatin C.\n\n'
            'Läs hela faktakollen om kreatinets biverkningar:\n{url}\n\n'
            'Faktabaserad konsumentguide från LevNytt.se. Ersätter inte medicinsk rådgivning.'
        ),
        'pin_title': 'Kreatin biverkningar: håravfall, njurar och kreatinin-blodprov',
        'pin_desc': 'Faktakoll på de tre vanligaste orosmomenten kring kreatin: DHT-studien 2009, friska njurar och varför kreatinin kan stiga på vårdcentralens blodprov.',
    },
    {
        'slot': 5,
        'date': '2027-01-04',
        'slug': 'zink-biverkningar-koppar',
        'file': 'zink-biverkningar-koppar.html',
        'board': 'halsa',
        'kicker': 'DOSERING & SÄKERHET · ZINK',
        'card_title': 'Zink biverkningar: illamående, kopparbrist och säker dos',
        'takeaway': 'Zink på tom mage ger ofta snabbt illamående. Långvarigt högt intag (över EFSA:s övre gräns 25 mg/dag) kan tränga ut koppar via metallotionein i tarmen.',
        'source': 'Källa: LevNytt.se · EFSA UL 25 mg/dag',
        'fb_caption': (
            'Har du någon gång blivit akut illamående 15 minuter efter en zinktablett?\n\n'
            'Det är en av de vanligaste men enklaste biverkningarna att undvika: ta aldrig zink på tom mage, utan alltid tillsammans med en måltid.\n\n'
            'En annan detalj få känner till: långvariga högdoser av zink (över EFSA:s övre gräns 25 mg/dag) kan blockera upptaget av koppar i tarmen och på sikt skapa kopparbrist.\n\n'
            'Se exakta gränsvärden, former och praktiska råd i vår zinkguide:\n{url}\n\n'
            'Faktabaserad konsumentguide från LevNytt.se. Ersätter inte medicinsk rådgivning.'
        ),
        'pin_title': 'Zink biverkningar: illamående, kopparbrist och EFSA:s gräns 25 mg',
        'pin_desc': 'Varför zink på tom mage ger illamående, hur höga doser påverkar kopparupptaget och var EFSA:s säkra övre gräns går (25 mg/dag).',
    },
    {
        'slot': 6,
        'date': '2027-01-06',
        'slug': 'neolife-sverige-arlig-genomgang',
        'file': 'neolife-sverige-arlig-genomgang.html',
        'board': 'stadning',
        'kicker': 'KONSUMENTGRANSKNING · NEOLIFE / GNLD',
        'card_title': 'NeoLife (GNLD) i Sverige: Super 10, priser & MLM-kritik',
        'takeaway': 'Super 10 (262 kr kund) ger 23,82 kr/liter vid 1:10-spädning (CLP-varning: ögonirritation). Vi redovisar svenska kundpriser 09.2026, FTC:s MLM-data och när vanligt kundkonto räcker.',
        'source': 'Källa: LevNytt.se · SE 09.2026 & FTC 2024',
        'fb_caption': (
            'Söker du på NeoLife eller det äldre namnet GNLD på svenska forum möts du av två helt olika bilder: '
            'kunder som använt Super 10 i årtionden, och skarp kritik mot MLM-branschen.\n\n'
            'Vi har samlat allt på ett ställe utan säljprat:\n'
            '- Rekommenderat kundpris (SE 09.2026): Super 10 ger 23,82 kr/liter vid 1:10-spädning (följ alltid etikettens CLP-varning för ögonirritation).\n'
            '- Tydliga svenska villkor: vid enstaka köp är vanligt kundkonto (0 kr årsavgift, 60 kr frakt) enklast; registrering (525 kr år 1) riktar sig till regelbundna köpare.\n'
            '- Öppen redovisning av FTC:s 2024-data, ångerrätt (30 dagar) och 90 % återköpsgaranti.\n\n'
            'Läs hela genomgången:\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928). Fakta före hype.'
        ),
        'pin_title': 'NeoLife (GNLD) i Sverige: Super 10 literpris, kundpriser & MLM-fakta',
        'pin_desc': 'Ärlig svensk genomgång av NeoLife (GNLD): kundpriser 09.2026, Super 10 (23,82 kr/l, CLP-varning ögonirritation), kund- och registreringsvillkor samt öppen FTC-fakta.',
    },
]


def extract_svg(rel_file: str) -> str:
    txt = (SITE_DIR / rel_file).read_text(encoding='utf-8')
    m = re.search(r'<figure\b[^>]*>.*?(<svg\b.*?</svg>).*?</figure>', txt, re.S | re.I)
    if not m:
        raise RuntimeError(f'No SVG figure found in {rel_file}')
    svg = m.group(1)
    # Prevent Liberation Sans fallback overflow on wide bottom note bars
    svg = re.sub(r'(<text\b[^>]*font-size=")11\.[0-9]("[^>]*>(?:Graviditet|Viktig säkerhetsregel)[^<]+</text>)', r'\g<1>9.6\g<2>', svg)
    svg = svg.replace('DOSZONING', 'DOSERING')
    if 'width=' not in svg.split('>')[0]:
        svg = svg.replace('<svg ', '<svg width="100%" height="auto" ', 1)
    return svg


def card_css(width: int, height: int) -> str:
    is_pin = height > width
    pad = '64px 58px' if is_pin else '54px 58px'
    title_sz = '46px' if is_pin else '38px'
    body_sz = '25px' if is_pin else '21px'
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
      padding: {pad};
      display: flex; flex-direction: column; justify-content: space-between;
      position: relative;
    }}
    .top-bar {{
      display: flex; justify-content: space-between; align-items: center;
      padding-bottom: 18px; border-bottom: 2px solid #E5DEC9;
    }}
    .brand {{ display: flex; align-items: center; gap: 14px; }}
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
      font-size: 14px; font-weight: 700; letter-spacing: 1.4px;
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
      font-size: {title_sz}; line-height: 1.16; font-weight: 700;
      color: #0D2C1E; margin-bottom: 20px;
    }}
    .svg-box {{
      background: #F4EFE4; border: 1.5px solid #D9CFB5; border-radius: 12px;
      padding: 14px; margin: 6px 0 18px;
      display: flex; align-items: center; justify-content: center;
    }}
    .svg-box svg {{ width: 100%; height: auto; max-height: {'560px' if is_pin else '410px'}; display: block; }}
    .takeaway {{
      background: #EEF3EC; border-left: 5px solid #1B4332; border-radius: 8px;
      padding: 18px 22px; font-size: {body_sz}; line-height: 1.44; color: #1A241E;
    }}
    .footer {{
      padding-top: 16px; border-top: 2px solid #E5DEC9;
      display: flex; justify-content: space-between; align-items: center; gap: 16px;
    }}
    .source {{ font-size: 16px; color: #5E5645; line-height: 1.3; }}
    .url-tag {{
      font-family: 'Liberation Mono', 'DejaVu Sans Mono', monospace;
      font-size: 16px; font-weight: 700; color: #1B4332;
      background: #EFE7D2; padding: 8px 14px; border-radius: 8px;
      white-space: nowrap;
    }}
    """


def render_card_html(item: dict, svg: str, width: int, height: int) -> str:
    css = card_css(width, height)
    return f"""<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><style>{css}</style></head>
<body>
  <div class="frame">
    <div class="top-bar">
      <div class="brand">
        <div class="badge">P&amp;P</div>
        <div>
          <div class="brand-name">LevNytt</div>
          <div class="brand-sub">FAKTA FÖRE HYPE · VÄRDE FÖRE PRIS</div>
        </div>
      </div>
      <div class="day-pill">NY GUIDE · {item['slot']}/6</div>
    </div>
    <div>
      <div class="kicker">{html.escape(item['kicker'])}</div>
      <h1>{html.escape(item['card_title'])}</h1>
      <div class="svg-box">{svg}</div>
      <div class="takeaway">{html.escape(item['takeaway'])}</div>
    </div>
    <div class="footer">
      <div class="source">{html.escape(item['source'])}</div>
      <div class="url-tag">levnytt.se</div>
    </div>
  </div>
</body></html>"""


def main() -> None:
    (OUT_DIR / 'facebook').mkdir(parents=True, exist_ok=True)
    (OUT_DIR / 'pinterest').mkdir(parents=True, exist_ok=True)

    posts = []
    with sync_playwright() as p:
        env = dict(os.environ)
        env['XDG_CONFIG_HOME'] = '/tmp/ln-chrome-cfg'
        env['XDG_CACHE_HOME'] = '/tmp/ln-chrome-cache'
        Path('/tmp/ln-chrome-cfg').mkdir(parents=True, exist_ok=True)
        Path('/tmp/ln-chrome-cache').mkdir(parents=True, exist_ok=True)
        browser = p.chromium.launch(
            executable_path='/usr/bin/google-chrome',
            headless=True,
            env=env,
            args=['--disable-crash-reporter', '--no-sandbox'],
        )
        fb_page = browser.new_page(viewport={'width': 1080, 'height': 1080})
        pin_page = browser.new_page(viewport={'width': 1000, 'height': 1500})

        for item in ITEMS:
            slot = item['slot']
            svg = extract_svg(item['file'])
            board_id, board_name = BOARDS[item['board']]

            fb_rel = f'facebook/levnytt-boost-{slot:02d}-{item["slug"]}.png'
            pin_rel = f'pinterest/levnytt-boost-pin-{slot:02d}-{item["slug"]}.png'

            fb_page.set_content(render_card_html(item, svg, 1080, 1080))
            fb_page.screenshot(path=str(OUT_DIR / fb_rel))

            pin_page.set_content(render_card_html(item, svg, 1000, 1500))
            pin_page.screenshot(path=str(OUT_DIR / pin_rel))

            fb_url = (
                f'{BASE_URL}/{item["slug"]}'
                f'?utm_source=facebook&utm_medium=social&utm_campaign=levnytt-boost-2026q4&utm_content=boost-{slot:02d}'
            )
            pin_url = (
                f'{BASE_URL}/{item["slug"]}'
                f'?utm_source=pinterest&utm_medium=social&utm_campaign=levnytt-boost-2026q4&utm_content=boost-{slot:02d}'
            )

            fb_caption = item['fb_caption'].format(url=fb_url)
            assert '—' not in fb_caption, f'Em-dash found in FB caption slot {slot}'
            assert '—' not in item['pin_title'], f'Em-dash found in Pin title slot {slot}'
            assert '—' not in item['pin_desc'], f'Em-dash found in Pin desc slot {slot}'

            d_str = item['date']
            posts.append({
                'slot': slot,
                'slug': item['slug'],
                'idempotencyKey': f'levnytt-boost-2026q4-slot-{slot:02d}-{item["slug"]}',
                'facebook': {
                    'scheduleDateUtc': f'{d_str}T16:30:00.000Z',
                    'scheduleDateCet': f'{d_str}T17:30:00+01:00',
                    'imageFile': fb_rel,
                    'remoteName': f'levnytt-boost-2026q4-fb-{slot:02d}.png',
                    'caption': fb_caption,
                    'url': fb_url,
                },
                'pinterest': {
                    'scheduleDateUtc': f'{d_str}T18:00:00.000Z',
                    'scheduleDateCet': f'{d_str}T19:00:00+01:00',
                    'imageFile': pin_rel,
                    'remoteName': f'levnytt-boost-2026q4-pin-{slot:02d}.png',
                    'boardId': board_id,
                    'boardName': board_name,
                    'title': item['pin_title'],
                    'description': item['pin_desc'],
                    'link': pin_url,
                },
            })

        browser.close()

    queue_file = OUT_DIR / 'social-queue-boost-6.json'
    queue_file.write_text(json.dumps({
        'generatedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
        'campaign': 'levnytt-boost-2026q4',
        'count': len(posts),
        'posts': posts,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'ok': True, 'count': len(posts), 'queueFile': str(queue_file)}))


if __name__ == '__main__':
    raise SystemExit('Legacy generic fact-card production retired by Owner 27 Dec. Run levnytt_official_continuous.py --source-topic TOPIC, use suitable official A/B assets unchanged or the approved NotebookLM/original workflow under the editorial standard. Existing approved assets remain available.')
    main()
