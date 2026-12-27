#!/usr/bin/env python3
"""
Generate 30-day Swedish fact-based social content pack + 60 Direction C PNG cards
(30 x 1080x1080 Facebook + 30 x 1000x1500 Pinterest) directly from levnytt.se
Top-10 articles, 10 inline SVG infographics, and /finns-det-billigare-alternativ.

Zero paid AI credits, zero hype, zero em-dashes, 100% grounded in levnytt.se facts.
"""
from __future__ import annotations

import csv
import datetime as dt
import html
import json
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE_DIR = Path('/home/Yampales/levnytt-site')
OUT_DIR = Path('/home/Yampales/profitandprivilege-media/levnytt-social-30d-2026-12')
BASE_URL = 'https://levnytt.se'
START_DATE = dt.date(2026, 12, 26)  # Day 1 = 2026-12-26 09:00 CET (08:00 UTC)

BOARDS = {
    'vetenskap': ('1151232792187766808', 'Vetenskap & Näring'),
    'halsa': ('1151232792188035184', 'LevNytt – Hälsa'),
    'livsstil': ('1151232792187766810', 'Hälsosam Livsstil'),
    'stadning': ('1151232792187766803', 'Hållbar Städning'),
    'kosttillskott': ('1151232792187766770', 'NeoLife Kosttillskott'),
    'historia': ('1151232792187766813', 'NeoLife Historia'),
}

# 10 Batch A (Infographic SVG cards)
BATCH_A = [
    {
        'slug': 'd-vitamin-och-solen',
        'file': 'd-vitamin-och-solen.html',
        'board': 'vetenskap',
        'kicker': 'SVERIGE · UVB & D-VITAMIN',
        'card_title': 'När räcker solen i Sverige för D-vitamin?',
        'takeaway': 'Från oktober till april står solen för lågt (UV-index under 3) på svenska breddgrader för egen hudproduktion.',
        'source': 'Källa: LevNytt.se · Svenska breddgrader 55-68° N',
        'fb_caption': (
            'Räcker dagsljuset i Sverige för att bilda D-vitamin året runt?\n\n'
            'Nej. Huden behöver UVB-strålning motsvarande minst UV-index 3. På svenska breddgrader (55-68° N) '
            'sker det främst mellan maj och september. Under oktober till april behöver D-vitamin i stället täckas via fet fisk, '
            'berikade livsmedel eller kosttillskott.\n\n'
            'Se hela månadskalendern och riktlinjerna på LevNytt:\n{url}\n\n'
            'Faktabaserad konsumentguide från LevNytt.se (oberoende NeoLife-distributör, Sponsor-ID 41-830928). '
            'Informationen ersätter inte medicinsk rådgivning.'
        ),
        'pin_title': 'När räcker solen i Sverige för D-vitamin? (UVB-kalender)',
        'pin_desc': 'Översikt över när solens UVB-strålning når UV-index 3 i Sverige (maj-september) och vad som gäller under vinterhalvåret oktober-april.',
        'keywords': 'd-vitamin, solen, sverige, uvb, kosttillskott, näring',
    },
    {
        'slug': 'magnesium-d-vitamin-kombination',
        'file': 'magnesium-d-vitamin-kombination.html',
        'board': 'vetenskap',
        'kicker': 'BIOKEMI · SAMSPEL I TRE STEG',
        'card_title': 'Därför behöver D-vitamin magnesium för att aktiveras',
        'takeaway': 'Både leverns omvandling till 25(OH)D och njurarnas aktivering till 1,25(OH)2D styrs av magnesiumberoende enzymer.',
        'source': 'Källa: LevNytt.se · Biokemisk översikt',
        'fb_caption': (
            'Många tar D-vitamin under vinterhalvåret utan att känna till hur kroppen faktiskt aktiverar det.\n\n'
            'Steg 1: Inaktivt D3 kommer från sol, mat eller tillskott.\n'
            'Steg 2: Levern omvandlar D3 till lagringsformen 25(OH)D med hjälp av magnesium.\n'
            'Steg 3: Njurarna aktiverar hormonformen 1,25(OH)2D, återigen med magnesium som nödvändig kofaktor.\n\n'
            'Läs hela genomgången av samspelet mellan magnesium och D-vitamin:\n{url}\n\n'
            'Oberoende konsumentinformation från LevNytt.se. Ingen medicinsk rekommendation.'
        ),
        'pin_title': 'Magnesium och D-vitamin: tre biokemiska steg i kroppen',
        'pin_desc': 'Se hur magnesium fungerar som kofaktor i både lever och njurar när D-vitamin omvandlas från inaktivt D3 till aktiv form.',
        'keywords': 'magnesium, d-vitamin, kombination, upptag, näring, kofaktor',
    },
    {
        'slug': 'nar-och-hur-ska-man-ta-omega-3',
        'file': 'nar-och-hur-ska-man-ta-omega-3.html',
        'board': 'vetenskap',
        'kicker': 'UPPTAG · BIOTILLGÄNGLIGHET',
        'card_title': 'Så påverkar måltiden upptaget av omega-3',
        'takeaway': 'En måltid med fett stimulerar gallsyror och pankreaslipas och kan ge upp till 3x bättre upptag än tom mage.',
        'source': 'Källa: LevNytt.se · Evidensbaserad guide om EPA & DHA',
        'fb_caption': (
            'Tar du omega-3 på tom mage till morgonkaffet?\n\n'
            'Omega-3-fettsyrorna EPA och DHA är fettlösliga. Fett i måltiden (t.ex. ägg, avokado eller olivolja) '
            'triggar gallsyror och pankreaslipas, vilket kan ge upp till cirka 3 gånger bättre upptag i tunntarmen '
            'och dessutom minska eftersmak av fisk.\n\n'
            'Läs hela guiden om när och hur man tar omega-3:\n{url}\n\n'
            'Faktabaserad konsumentguide från LevNytt.se.'
        ),
        'pin_title': 'När ska man ta omega-3? Därför gör fett i måltiden skillnad',
        'pin_desc': 'Fett i måltiden stimulerar gallsyror och pankreaslipas, vilket ger upp till 3x bättre upptag av EPA och DHA jämfört med tom mage.',
        'keywords': 'omega-3, epa, dha, upptag, fiskolja, timing',
    },
    {
        'slug': 'kreatin',
        'file': 'kreatin.html',
        'board': 'vetenskap',
        'kicker': 'FORSKNING · ISSN-ÖVERSIKT',
        'card_title': 'Kreatin: laddningsfas vs jämn dagsdos',
        'takeaway': '20 g/dag i 5-7 dagar fyller depåerna snabbare, men 3-5 g/dag ger exakt samma muskelmättnad på 3-4 veckor.',
        'source': 'Källa: LevNytt.se · Baserat på ISSN:s positionspapper',
        'fb_caption': (
            'Måste man köra en tung laddningsfas på 20 gram per dag när man börjar med kreatin?\n\n'
            'Nej. Enligt ISSN:s genomgång av kreatinmonohydrat ger en jämn dagsdos på 3-5 gram exakt samma '
            'muskelmättnad efter cirka 3-4 veckor, och upplevs ofta som skonsammare för magen.\n\n'
            'Läs hela faktasammanställningen om kreatin, dosering och biverkningar:\n{url}\n\n'
            'Oberoende kunskapsguide från LevNytt.se.'
        ),
        'pin_title': 'Kreatin dosering: laddningsfas vs 3-5 g per dag (ISSN)',
        'pin_desc': 'Jämförelse av kreatinmonohydrat: laddningsfas (20 g/dag) ger snabbare mättnad, men 3-5 g/dag når samma nivå på 3-4 veckor.',
        'keywords': 'kreatin, dosering, laddningsfas, träning, kosttillskott, issn',
    },
    {
        'slug': 'fiberrika-livsmedel',
        'file': 'fiberrika-livsmedel.html',
        'board': 'halsa',
        'kicker': 'KOSTFIBER · NNR 2023',
        'card_title': 'Kostfiber i Sverige: dagsmål och fem täta källor',
        'takeaway': 'Medelsvensken äter 15-20 g fiber/dag mot rekommendationen 25-35 g. Chiafrön, linfrön, havrekli, linser och hallon hjälper.',
        'source': 'Källa: LevNytt.se · Livsmedelsverket / NNR 2023',
        'fb_caption': (
            'Hur långt ifrån fiberrekommendationen ligger en vanlig svensk vardag?\n\n'
            'Medelsvensken får i sig cirka 15-20 gram kostfiber per dag, medan Livsmedelsverket och NNR 2023 '
            'rekommenderar 25-35 gram dagligen. Fem täta livsmedelskällor per 100 g: chiafrön (~34 g), krossade linfrön (~27 g), '
            'havrekli (~15 g), röda linser (~11 g) och hallon (~6,5 g). Öka alltid gradvis tillsammans med vatten.\n\n'
            'Hela tabellen och råden finns här:\n{url}'
        ),
        'pin_title': 'Fiberrika livsmedel: dagsmål 25-35 g och 5 täta källor',
        'pin_desc': 'Jämförelse av svenskt fiberintag (15-20 g/dag) mot NNR 2023 (25-35 g/dag) samt fiberinnehåll i chiafrön, linfrön, havrekli, linser och hallon.',
        'keywords': 'kostfiber, fiberrika livsmedel, maghälsa, nnr 2023, näring',
    },
    {
        'slug': 'zink-immunforsvar-hud-testosteron',
        'file': 'zink-immunforsvar-hud-testosteron.html',
        'board': 'vetenskap',
        'kicker': 'MINERALER · EFSA SÄKER GRÄNS',
        'card_title': 'Zinkdosering: dagsbehov vs övre säker gräns',
        'takeaway': 'Normalt dagsbehov är 7-11 mg/dag. EFSA:s övre säkra gräns (UL) är 25 mg/dag totalt - höga doser hämmar koppar.',
        'source': 'Källa: LevNytt.se · EFSA riktvärden för vuxna',
        'fb_caption': (
            'Mer zink är inte alltid bättre.\n\n'
            'Normalt dagsbehov för vuxna ligger kring 7-9 mg för kvinnor och 9-11 mg för män. '
            'EFSA:s övre säkra intagsgräns (UL) är 25 mg totalt per dag från både mat och tillskott. '
            'Långvariga megadoser kan ge illamående och hämma kroppens kopparupptag.\n\n'
            'Läs hela zinkguiden med behov, upptag och säkerhetsgränser:\n{url}'
        ),
        'pin_title': 'Zinkdosering: dagsbehov 7-11 mg och EFSA gräns 25 mg/dag',
        'pin_desc': 'Översikt över normalt zinkbehov för kvinnor och män samt varför EFSA sätter övre säker gräns vid 25 mg/dag för att undvika kopparbrist.',
        'keywords': 'zink, dosering, efsa, mineraler, immunförsvar, koppar',
    },
    {
        'slug': 'nar-ska-man-ta-kosttillskott-timingguide',
        'file': 'nar-ska-man-ta-kosttillskott-timingguide.html',
        'board': 'livsstil',
        'kicker': 'TIMINGGUIDE · DYGNSRYTM',
        'card_title': 'När på dygnet tas olika kosttillskott bäst?',
        'takeaway': 'Morgon med mat: B/C, D-vitamin, omega-3. Separat under dagen: järn (ej med kaffe/kalcium). Kväll: magnesium.',
        'source': 'Källa: LevNytt.se · Generell guide för friska vuxna',
        'fb_caption': (
            'Behöver allt tas i en enda handfull på morgonen?\n\n'
            'Kort praktisk översikt för friska vuxna:\n'
            '- Frukost med fett: D-vitamin, omega-3 samt vattenlösliga B- och C-vitaminer.\n'
            '- Separat under dagen: järn (vid konstaterat behov) med C-vitamin men skilt från kaffe, te och kalcium; zink och multivitamin med mat.\n'
            '- Kväll: många föredrar magnesium till middag eller läggdags.\n\n'
            'Se hela timingguiden och viktiga undantag vid läkemedel:\n{url}'
        ),
        'pin_title': 'Timingguide: när på dygnet tar man olika kosttillskott?',
        'pin_desc': 'Enkel dygnsöversikt för B-vitamin, C-vitamin, D-vitamin, omega-3, järn, zink och magnesium utifrån upptag och tolerans.',
        'keywords': 'kosttillskott, timing, morgon, kväll, magnesium, d-vitamin, omega-3',
    },
    {
        'slug': 'cellmembran-funktion',
        'file': 'content/articles/cellmembran-funktion.html',
        'board': 'vetenskap',
        'kicker': 'CELLBIOLOGI · GRUNDLÄGGANDE',
        'card_title': 'Så är cellmembranet (plasmamembranet) uppbyggt',
        'takeaway': 'Ett dubbelt fosfolipidlager med inbäddade steroler och transportproteiner styr vad som släpps in och ut ur cellen.',
        'source': 'Källa: LevNytt.se · Cellbiologi på klartextsvenska',
        'fb_caption': (
            'Cellmembranet är inte bara en passiv vägg runt cellen.\n\n'
            'Det består av ett dubbelt fosfolipidlager förstärkt med steroler för stabilitet och flexibilitet, '
            'samt specialiserade transportproteiner som fungerar som portvakter för näring in och avfall ut.\n\n'
            'Utforska vår illustrerade grundguide om cellmembranets funktion:\n{url}'
        ),
        'pin_title': 'Cellmembranets uppbyggnad: fosfolipider, steroler och proteiner',
        'pin_desc': 'Pedagogisk skiss över hur plasmamembranets dubbellager, steroler och transportkanaler reglerar utbytet in och ut ur cellen.',
        'keywords': 'cellmembran, plasmamembran, fosfolipider, cellbiologi, näring',
    },
    {
        'slug': 'nattblindhet',
        'file': 'nattblindhet.html',
        'board': 'halsa',
        'kicker': 'ÖGONHÄLSA · SYMTOMÖVERSIKT',
        'card_title': 'Fyra vanliga orsaker till nattblindhet (nyktalopi)',
        'takeaway': 'Nattblindhet är ett symtom, inte en egen diagnos. Optik, lins, näthinna och näringsstatus behöver skiljas åt hos optiker/läkare.',
        'source': 'Källa: LevNytt.se · Faktabaserad symtomöversikt',
        'fb_caption': (
            'Svårt att se tydligt vid mörkerkörning? Nattblindhet (nyktalopi) är ett symtom med flera helt olika orsaker:\n\n'
            '1. Optik: okorrigerad närsynthet eller astigmatism märks mer när pupillen vidgas.\n'
            '2. Lins: begynnande grå starr minskar ljusinsläpp och ger bländning.\n'
            '3. Näthinna: ärftliga tillstånd som påverkar stavcellerna.\n'
            '4. Näringsstatus: t.ex. A-vitaminbrist (ovanligt i Sverige men viktigt vid nedsatt fettupptag).\n\n'
            'Börja alltid med en ögonundersökning. Läs hela guiden:\n{url}'
        ),
        'pin_title': 'Nattblindhet (nyktalopi): 4 vanliga orsaker att känna till',
        'pin_desc': 'Översikt över optiska fel, grå starr, näthinnetillstånd och näringsbrist som orsaker till nattblindhet samt när synundersökning behövs.',
        'keywords': 'nattblindhet, nyktalopi, ögonhälsa, mörkerseende, syn',
    },
    {
        'slug': 'direktforsaljning-fakta',
        'file': 'direktforsaljning-fakta.html',
        'board': 'historia',
        'kicker': 'JURIDISK KONTROLL · FTC 2024',
        'card_title': 'Laglig direktförsäljning vs pyramidspel',
        'takeaway': 'FTC:s granskning (70 MLM-bolag 2024): kontrollera verklig extern kundförsäljning, återköpspolicy och nettoresultat efter kostnader.',
        'source': 'Källa: LevNytt.se · FTC Koscot-standard & 2024-rapport',
        'fb_caption': (
            'Hur skiljer tillsynsmyndigheter laglig direktförsäljning från ett olagligt pyramidspel?\n\n'
            'Tre kontrollpunkter enligt FTC:s principer:\n'
            '- Kommer intäkterna från verkliga slutkunder utanför nätverket, eller från rekrytering?\n'
            '- Finns tydlig ångerrätt och återköpspolicy utan krav på dyrt startlager?\n'
            '- Redovisas verkliga nettoresultat? I FTC:s genomgång 2024 av 70 MLM-bolag tjänade de flesta deltagare '
            '1 000 USD eller mindre per år före kostnader.\n\n'
            'Läs hela vår sakliga faktakontroll om direktförsäljning:\n{url}\n\n'
            'Oberoende konsumentguide från LevNytt.se (Sponsor-ID 41-830928). Inga inkomstlöften.'
        ),
        'pin_title': 'Direktförsäljning vs pyramidspel: 3 kontrollpunkter (FTC)',
        'pin_desc': 'Faktabaserad jämförelse av laglig direktförsäljning och pyramidspel utifrån extern efterfrågan, återköpspolicy och FTC:s data 2024.',
        'keywords': 'direktförsäljning, mlm, pyramidspel, ftc, konsumenträtt, fakta',
    },
]

# 10 Batch B (Myth vs Fact / Consumer Question cards from the same Top-10 articles)
BATCH_B = [
    {
        'slug': 'kreatin',
        'board': 'vetenskap',
        'kicker': 'MYT VS FAKTA · KREATIN',
        'question': 'Behöver man ta paus ("cykla") från kreatin?',
        'bullets': [
            'Långtidsstudier på friska vuxna har inte visat något behov av uppehåll vid normal dagsdos (3-5 g/dag).',
            'Kroppens egen kreatinproduktion återgår normalt när man slutar med tillskott.',
            'Viktuppgång i början (ca 1-2 kg) beror främst på ökad vätska inne i muskelcellerna, inte kroppsfett.',
        ],
        'source': 'Faktagranskad översikt · LevNytt.se/kreatin',
        'fb_caption': (
            'Myt vs fakta om kreatin: Behöver man cykla eller ta uppehåll?\n\n'
            'Forskning på friska vuxna visar inget behov av uppehåll vid standarddosen 3-5 g kreatinmonohydrat per dag. '
            'En mindre viktökning i starten beror på vätskeinlagring i muskelcellerna, inte fett.\n\n'
            'Har du njursjukdom eller tar läkemedel ska du alltid stämma av med läkare först. Läs hela evidensguiden:\n{url}'
        ),
        'pin_title': 'Myt vs fakta: behöver man cykla kreatin?',
        'pin_desc': 'Vad forskningen säger om långtidsanvändning av 3-5 g kreatinmonohydrat per dag, vätskeinlagring och säkerhet.',
        'keywords': 'kreatin, myter, fakta, dosering, träning, kosttillskott',
    },
    {
        'slug': 'd-vitamin-och-solen',
        'board': 'vetenskap',
        'kicker': 'FRÅGA & SVAR · SVERIGE',
        'question': 'Bildar man D-vitamin bakom ett soligt fönster i mars?',
        'bullets': [
            'Vanligt fönsterglas blockerar nästan all UVB-strålning som krävs för hudens D-vitaminproduktion.',
            'I mars står solen dessutom fortfarande för lågt i stora delar av Sverige för att ge tillräcklig UVB.',
            'Under vinterhalvåret är fet fisk, berikade mejeri-/växtprodukter och eventuellt tillskott huvudkällorna.',
        ],
        'source': 'Faktakoll · LevNytt.se/d-vitamin-och-solen',
        'fb_caption': (
            'Skön vårsol genom köksfönstret i mars, ger det D-vitamin?\n\n'
            'Nej, av två skäl: vanligt fönsterglas stoppar UVB-strålningen som huden behöver, och i mars når solen '
            'dessutom sällan upp till UV-index 3 i Sverige.\n\n'
            'Se exakt vilka månader solen faktiskt räcker på svenska breddgrader:\n{url}'
        ),
        'pin_title': 'Ger sol genom fönster D-vitamin? Fakta för Sverige',
        'pin_desc': 'Varför fönsterglas blockerar UVB och varför solen i Sverige ger egen D-vitaminproduktion främst maj till september.',
        'keywords': 'd-vitamin, sol, fönster, uvb, sverige, vinter',
    },
    {
        'slug': 'magnesium-d-vitamin-kombination',
        'board': 'vetenskap',
        'kicker': 'FRÅGA & SVAR · NÄRINGSSAMSPEL',
        'question': 'Kan höga doser D-vitamin öka behovet av magnesium?',
        'bullets': [
            'Enzymerna som transporterar och aktiverar D-vitamin i blodet, levern och njurarna förbrukar magnesium.',
            'Lågt magnesiumintag kan göra att D-vitaminnivån svarar sämre trots tillskott.',
            'Basera alltid intaget på magnesiumrik mat först: baljväxter, fullkorn, frön, nötter och gröna blad.',
        ],
        'source': 'Biokemisk översikt · LevNytt.se/magnesium-d-vitamin-kombination',
        'fb_caption': (
            'Varför nämns ofta magnesium när man pratar om D-vitamin?\n\n'
            'Kroppens enzymer som omvandlar D-vitamin till aktiv form i lever och njurar är magnesiumberoende. '
            'Utan tillräckligt magnesium i kosten fungerar aktiveringen sämre.\n\n'
            'Läs vår genomgång av samspelet och vilka livsmedel som ger mest magnesium:\n{url}'
        ),
        'pin_title': 'Varför D-vitamin och magnesium hänger ihop i kroppen',
        'pin_desc': 'Förklaring på hur magnesiumberoende enzymer aktiverar D-vitamin och hur du täcker behovet via kost och eventuellt tillskott.',
        'keywords': 'magnesium, d-vitamin, samspel, näring, kost',
    },
    {
        'slug': 'nar-och-hur-ska-man-ta-omega-3',
        'board': 'halsa',
        'kicker': 'PRAKTISKT TIPS · OMEGA-3',
        'question': 'Hur slipper man fisksmak av omega-3-kapslar?',
        'bullets': [
            'Ta kapseln mitt i en måltid som innehåller lite fett, inte före eller på tom mage.',
            'Förvara kapslarna svalt och mörkt för att minska oxidation och härskning.',
            'Regelbundenhet dag för dag är viktigare än exakt klockslag.',
        ],
        'source': 'Konsumentguide · LevNytt.se/nar-och-hur-ska-man-ta-omega-3',
        'fb_caption': (
            'Tre enkla vanor som både förbättrar upptaget av omega-3 och minskar eftersmak av fisk:\n\n'
            '1. Ta kapseln mitt i en måltid med fett (inte på tom mage).\n'
            '2. Förvara burken svalt och skyddat från ljus.\n'
            '3. Välj en tidpunkt du faktiskt kommer ihåg varje dag.\n\n'
            'Läs hela guiden om timing och upptag av EPA och DHA:\n{url}'
        ),
        'pin_title': '3 enkla tips: bättre omega-3-upptag och mindre fisksmak',
        'pin_desc': 'Ta omega-3 mitt i en måltid med fett, förvara svalt och håll en enkel daglig rutin för bättre upptag.',
        'keywords': 'omega-3, fiskolja, upptag, tips, kosttillskott',
    },
    {
        'slug': 'fiberrika-livsmedel',
        'board': 'halsa',
        'kicker': 'PRAKTISKT RÅD · MAGHÄLSA',
        'question': 'Varför blir magen uppblåst när man plötsligt äter mer fiber?',
        'bullets': [
            'Tarmfloran behöver 1-2 veckor för att anpassa sig till en större mängd fermenterbara kostfibrer.',
            'Öka stegvis med ca 3-5 g extra per dag i stället för att dubbla intaget över en natt.',
            'Drick tillräckligt med vatten eftersom lösliga och olösliga fibrer binder vätska i tarmen.',
        ],
        'source': 'Livsmedelsverket / NNR 2023 · LevNytt.se/fiberrika-livsmedel',
        'fb_caption': (
            'Får du orolig mage när du försöker äta mer kostfiber?\n\n'
            'Det vanligaste misstaget är att gå från 15 till 35 gram över en natt. Tarmbakterierna behöver gradvis '
            'anpassning, och fibrer kräver vätska för att arbeta smidigt.\n\n'
            'Se vår lista över fiberrika livsmedel och hur du trappar upp skonsamt:\n{url}'
        ),
        'pin_title': 'Öka fiberintaget utan uppblåst mage: 3 enkla regler',
        'pin_desc': 'Trappa upp kostfiber gradvis under 1-2 veckor och drick vatten så hinner tarmfloran anpassa sig mot NNR-målet 25-35 g/dag.',
        'keywords': 'kostfiber, mage, tarmflora, fibrer, mat',
    },
    {
        'slug': 'zink-immunforsvar-hud-testosteron',
        'board': 'vetenskap',
        'kicker': 'SÄKERHETSKOLL · ZINK',
        'question': 'Varför kan för mycket zink leda till kopparbrist?',
        'bullets': [
            'Höga zinkdoser ökar proteinet metallotionein i tarmväggen som binder koppar och hindrar upptag.',
            'EFSA anger 25 mg/dag som övre säker gräns (UL) från kost och tillskott tillsammans.',
            'Håll koll på totaldosen om du tar både multivitamin och separat zinktillskott.',
        ],
        'source': 'EFSA riktvärden · LevNytt.se/zink-immunforsvar-hud-testosteron',
        'fb_caption': (
            'Tar du både multivitamin och ett separat zinktillskott?\n\n'
            'Räkna ihop den totala dagsdosen. Långvarigt zinkintag över EFSA:s övre säkra gräns (25 mg/dag totalt) '
            'kan blockera kroppens upptag av koppar.\n\n'
            'Läs hela vår evidensgenomgång om zink, dosering och säkerhetsmarginaler:\n{url}'
        ),
        'pin_title': 'Zink och koppar: därför ska du kontrollera totaldosen',
        'pin_desc': 'Höga zinkdoser hämmar kopparupptaget i tarmen. Se dagsbehov (7-11 mg) och EFSA:s övre säkra gräns (25 mg/dag).',
        'keywords': 'zink, koppar, säkerhet, efsa, mineraler, kosttillskott',
    },
    {
        'slug': 'nar-ska-man-ta-kosttillskott-timingguide',
        'board': 'livsstil',
        'kicker': 'UPPTAG · VANLIGT MISSTAG',
        'question': 'Varför bör järn inte tas tillsammans med morgonkaffet?',
        'bullets': [
            'Polyfenoler i kaffe och te samt kalcium i mjölkprodukter kan minska upptaget av järn tydligt.',
            'C-vitamin (t.ex. paprika, citrus eller bär) hjälper däremot kroppen att ta upp icke-hemjärn.',
            'Järntillskott bör bara tas vid konstaterat behov eller i samråd med vården.',
        ],
        'source': 'Timingguide · LevNytt.se/nar-ska-man-ta-kosttillskott-timingguide',
        'fb_caption': (
            'Tar du järntillskott ihop med kaffe, te eller mejeriprodukter?\n\n'
            'Ämnen i kaffe, te och kalcium kan hämma järnupptaget i tarmen. Ett enkelt avstånd på 1-2 timmar '
            'samt lite C-vitamin till dosen gör stor skillnad.\n\n'
            'Hela dygnsguiden för timing av kosttillskott finns på LevNytt:\n{url}'
        ),
        'pin_title': 'Järntillskott och kaffe: så undviker du sämre upptag',
        'pin_desc': 'Kaffe, te och kalcium kan hämma järnupptaget medan C-vitamin stödjer det. Se hela dygnsguiden på LevNytt.',
        'keywords': 'järn, kaffe, upptag, c-vitamin, kosttillskott, timing',
    },
    {
        'slug': 'cellmembran-funktion',
        'board': 'vetenskap',
        'kicker': 'CELLBIOLOGI · FÖRENKLAT',
        'question': 'Vad har fettsyror i kosten med dina cellmembran att göra?',
        'bullets': [
            'Cellmembranets dubbellager består av fosfolipider som byggs av fettsyror från kosten.',
            'Sammansättningen av mättade och omättade fettsyror samt steroler påverkar membranets rörlighet.',
            'En varierad kost med fisk, grönsaker, fullkorn, nötter och växtoljor ger byggstenarna.',
        ],
        'source': 'Grundguide · LevNytt.se/cellmembran-funktion',
        'fb_caption': (
            'Visste du att fettkvaliteten i maten bokstavligen blir en del av dina cellväggar?\n\n'
            'Varje cell omges av ett dubbelt fosfolipidlager vars flexibilitet och transportfunktioner påverkas av '
            'de fettsyror och steroler som ingår i kosten.\n\n'
            'Läs vår lättförståeliga genomgång av hur cellmembranet fungerar:\n{url}'
        ),
        'pin_title': 'Hur kosten påverkar cellmembranets byggstenar',
        'pin_desc': 'Enkel förklaring av fosfolipider, steroler och hur fettsyror från kosten bygger kroppens cellmembran.',
        'keywords': 'cellmembran, fosfolipider, fettsyror, näring, cellbiologi',
    },
    {
        'slug': 'nattblindhet',
        'board': 'halsa',
        'kicker': 'FAKTKOLL · MÖRKERSEENDE',
        'question': 'Kan morötter bota nattblindhet?',
        'bullets': [
            'Betakaroten (förstadium till A-vitamin) hjälper bara om orsaken verkligen är A-vitaminbrist.',
            'I Sverige beror försämrat mörkerseende oftast på brytningsfel, grå starr eller ögonsjukdom.',
            'Boka en vanlig syn- eller ögonundersökning i stället för att gissa med kosttillskott.',
        ],
        'source': 'Ögonhälsa · LevNytt.se/nattblindhet',
        'fb_caption': (
            'Hjälper morötter mot sämre mörkerseende?\n\n'
            'Bara i det ovanliga fall där orsaken faktiskt är A-vitaminbrist. I Sverige beror nattblindhet betydligt '
            'oftare på astigmatism, närsynthet eller grå starr, som aldrig försvinner med kosttillskott.\n\n'
            'Läs vår genomgång av de fyra vanligaste orsakerna till nattblindhet:\n{url}'
        ),
        'pin_title': 'Hjälper morötter mot nattblindhet? Faktakoll på LevNytt',
        'pin_desc': 'Varför sämre mörkerseende i Sverige oftast beror på optik eller lins snarare än A-vitaminbrist, och när du bör boka synkontroll.',
        'keywords': 'nattblindhet, morötter, a-vitamin, mörkerseende, ögonhälsa',
    },
    {
        'slug': 'direktforsaljning-fakta',
        'board': 'historia',
        'kicker': 'KONSUMENTKONTROLL · MLM',
        'question': 'Tre frågor innan du tackar ja till ett direktförsäljningsbolag',
        'bullets': [
            'Skulle du själv köpa produkterna till ordinarie pris även utan någon affärsmöjlighet?',
            'Vilka fasta årsavgifter, fraktkostnader och återköpsregler gäller svart på vitt?',
            'Redovisas verklig medianinkomst efter kostnader i stället för enstaka toppexempel?',
        ],
        'source': 'Oberoende checklista · LevNytt.se/direktforsaljning-fakta',
        'fb_caption': (
            'Funderar du på att testa ett direktförsäljningsbolag? Ställ dessa tre frågor först:\n\n'
            '1. Skulle du vilja använda produkterna även om affärsmodellen inte fanns?\n'
            '2. Finns tydlig ångerrätt och återköpsgaranti utan krav på lager?\n'
            '3. Granskar du verkliga kostnader och netto, inte bara handplockade framgångshistorier?\n\n'
            'Hela vår sakliga guide om direktförsäljning och FTC:s data:\n{url}\n\n'
            'Oberoende konsumentinformation från LevNytt.se (Sponsor-ID 41-830928). Inga inkomstlöften.'
        ),
        'pin_title': '3 frågor att ställa innan du börjar med direktförsäljning',
        'pin_desc': 'Saklig konsumentchecklista för att utvärdera direktförsäljningsbolag: produktvärde, ångerrätt och realistiska kostnader.',
        'keywords': 'direktförsäljning, checklista, konsumentråd, mlm, fakta',
    },
]

# 10 Batch C (Savings Calculator & Price-per-use Math from /finns-det-billigare-alternativ)
BATCH_C = [
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'stadning',
        'kicker': 'SPARKALKYLATOR · LDC KONCENTRAT',
        'headline': '276 kr för 1 liter blir 46,00 kr per färdig liter',
        'stat_big': '46,00 kr / liter',
        'stat_sub': '1 liter LDC koncentrat + 5 liter vatten = 6 liter färdigt rengöringsmedel (1:5)',
        'bullets': [
            'Många jämför priset på flaskan i stället för kostnaden för färdigblandad produkt.',
            'Du slipper betala transport och plast för 5 liter vanligt kranvatten.',
            'Testa egna priser direkt i LevNytts interaktiva kalkylator.',
        ],
        'source': 'Riktpris kontrollerat 23 dec 2026 · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'Vad kostar koncentrerat rengöringsmedel egentligen per färdig liter?\n\n'
            'Exempel med Golden LDC (riktpris 276 kr/l, kontrollerat 23 dec 2026):\n'
            '1 liter koncentrat + 5 liter vatten (1:5) = 6 liter färdig produkt = 46,00 kr/liter.\n\n'
            'Räkna själv och jämför med ditt nuvarande disk- och allrengöringsmedel i vår sparkalkylator:\n{url}\n\n'
            'Oberoende NeoLife-distributör (Sponsor-ID 41-830928). Vi visar matematiken så att du kan jämföra själv.'
        ),
        'pin_title': 'Koncentrat vs färdigblandat: 46 kr/liter färdig LDC (1:5)',
        'pin_desc': 'Räkna ut verkligt pris per färdig liter för Golden LDC (1:5 spädning) i LevNytts kostnadsfria sparkalkylator.',
        'keywords': 'rengöringsmedel, koncentrat, ldc, spara pengar, städning, kalkylator',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'stadning',
        'kicker': 'SPARKALKYLATOR · SUPER 10',
        'headline': 'Super 10 späds 1:10 till 23,82 kr per färdig liter',
        'stat_big': '23,82 kr / liter',
        'stat_sub': '1 liter Super 10 (262 kr) + 10 liter vatten = 11 liter lättrengöring (grov 1:3 = 65,50 kr/l)',
        'bullets': [
            'Lätt rengöring (1:10) ger 11 färdiga liter för cirka 23,82 kr per liter.',
            'Grovrengöring och fett (1:3) ger 4 färdiga liter för cirka 65,50 kr per liter.',
            'En enda koncentratflaska ersätter flera färdigblandade sprayflaskor i plast.',
        ],
        'source': 'Riktpris kontrollerat 23 dec 2026 · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'En flaska Super 10 kostar 262 kr på hyllan, men vad blir literpriset när den späds hemma?\n\n'
            '- Lätt rengöring (1:10): 11 liter färdig lösning = 23,82 kr/liter.\n'
            '- Grovrengöring (1:3): 4 liter färdig lösning = 65,50 kr/liter.\n\n'
            'Justera pris och spädning själv i sparkalkylatorn:\n{url}\n\n'
            'Oberoende NeoLife-distributör (Sponsor-ID 41-830928).'
        ),
        'pin_title': 'Super 10 literpris: 23,82 kr/l vid 1:10 spädning (kalkylator)',
        'pin_desc': 'Se vad 1 liter Golden Super 10 kostar per färdig liter vid både lätt rengöring (1:10) och grovrengöring (1:3).',
        'keywords': 'super 10, rengöring, koncentrat, spara pengar, städning',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'kosttillskott',
        'kicker': 'ÄRLIG GENOMGÅNG · KUND VS REGISTRERING',
        'headline': 'När räcker vanligt kundkonto utan årsavgift?',
        'stat_big': '0 kr årsavgift',
        'stat_sub': 'Handlar du sällan eller bara vill testa? Vanligt kundkonto har 0 kr avgift och 60 kr DHL-frakt',
        'bullets': [
            'Som vanlig kund betalar du rekommenderat kundpris, 0 kr årsavgift och 60 kr frakt (DHL Servicepoint).',
            'Återförsäljarregistrering kostar 525 kr år 1 (förnyelse 500 kr/år) och ger 0 kr frakt på Stående order.',
            'Registrerade återförsäljare ser återförsäljarprislistan i inloggat läge, helt utan säljkrav.',
        ],
        'source': 'Öppen kalkyl · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'De flesta säljare säger att medlemskap alltid lönar sig. Verkligheten beror på hur ofta du beställer.\n\n'
            'För enstaka köp är vanligt kundkonto enklast: 0 kr årsavgift, 60 kr DHL-frakt och 100 % nöjd-kund-returrätt. '
            'Återförsäljarregistrering kostar 525 kr år 1 (förnyelse 500 kr/år), ger 0 kr frakt på Stående order och tillgång '
            'till återförsäljarprislistan i inloggat läge utan säljkrav.\n\n'
            'Jämför literpris och årlig fraktkostnad i vår öppna kalkylator:\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928). Vi förklarar, du bestämmer.'
        ),
        'pin_title': 'Ärlig kalkyl: när räcker vanligt NeoLife-kundkonto?',
        'pin_desc': 'Jämför vanligt kundkonto (0 kr årsavgift, 60 kr frakt) med återförsäljarregistrering (525 kr år 1, 0 kr frakt på Stående order) på LevNytt.',
        'keywords': 'neolife, kund, registrering, frakt, kalkylator, konsumentguide',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'kosttillskott',
        'kicker': 'KOSTNAD PER DAG · KUNDPRIS SE 09.2026',
        'headline': 'Vad kostar NeoLife per dag eller färdig liter?',
        'stat_big': '22,20 kr / dag',
        'stat_sub': 'Rekommenderat kundpris: Pro Vitality+ 22,20 kr/dag · Super 10 (1:10) 23,82 kr/l · Creatine 4,74 kr/port.',
        'bullets': [
            'Jämför alltid kostnad per dagsdos eller färdig brukslösning istället för burkpriset.',
            'Super 10 (262 kr/l, 1:10) ger 23,82 kr/liter (CLP-varning: orsakar allvarlig ögonirritation).',
            'Officiell svensk kundprislista och produktetiketter finns länkade öppet på LevNytt.se.',
        ],
        'source': 'Officiell svensk kundprislista SE 09.2026 · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'Vad kostar NeoLife egentligen per dag eller färdig liter enligt officiell svensk kundprislista (SE 09.2026)?\n\n'
            '- Pro Vitality+ (30 dagsdoser, 666 kr): 22,20 kr/dag\n'
            '- Super 10 (1 l, 262 kr, spädd 1:10): 23,82 kr/liter (följ alltid etikettens CLP-varning för ögonirritation)\n'
            '- NeoLife Creatine (309 g, 417 kr): 4,74 kr/portion\n\n'
            'Jämför själv i vår öppna literpris- och fraktkalkylator (utan inloggning):\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928). Inga försäljningskrav.'
        ),
        'pin_title': 'Kostnad per dag och färdig liter: NeoLife SE 09.2026',
        'pin_desc': 'Se rekommenderat kundpris per dag och färdig liter (SE 09.2026) samt årlig fraktjämförelse i LevNytts öppna kalkylator.',
        'keywords': 'kostnad per dag, literpris, neolife, kalkylator, hushållsekonomi',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'stadning',
        'kicker': 'MILJÖ & PLAST · KONCENTRAT',
        'headline': 'Betala inte för frakt av vanligt kranvatten',
        'stat_big': '1 flaska = 6-11 liter',
        'stat_sub': 'Färdigblandade städprodukter i butik består till största delen av vatten',
        'bullets': [
            'När du späder koncentrat hemma minskar både antal plastflaskor och transportvikt.',
            'LDC (1:5) ger 6 färdiga liter och Super 10 (1:10) ger 11 färdiga liter.',
            'Jämför både miljöavtryck och literpris på samma sida.',
        ],
        'source': 'Konsumentperspektiv · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'De flesta färdigblandade rengöringsflaskor i butik består till största delen av vatten.\n\n'
            'Det betyder att du betalar för att transportera vatten och återvinna ny engångsplast varje månad. '
            'Med koncentrat (1:5 till 1:10) tillsätter du kranvattnet själv hemma.\n\n'
            'Jämför verkligt literpris i vår sparkalkylator:\n{url}\n\n'
            'Oberoende NeoLife-distributör (Sponsor-ID 41-830928).'
        ),
        'pin_title': '1 koncentratflaska = 6 till 11 liter färdigt rengöringsmedel',
        'pin_desc': 'Minska plastförpackningar och kostnad per användning genom att späda koncentrat hemma. Testa kalkylatorn på LevNytt.',
        'keywords': 'hållbar städning, plastbanta, koncentrat, rengöringsmedel, spara pengar',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'kosttillskott',
        'kicker': 'FRAKTKALKYL · KUND VS STÅENDE ORDER',
        'headline': 'Vad kostar frakten på 12 beställningar per år?',
        'stat_big': '720 kr vs 0 kr',
        'stat_sub': 'Kundfrakt DHL Servicepoint: 60 kr/order (720 kr/år vid 12 ordrar) · Stående order: 0 kr frakt',
        'bullets': [
            'Vid 12 årliga kundköp via DHL Servicepoint blir frakten 720 kr/år (125 kr/order vid hemleverans).',
            'Med registrering (525 kr år 1, förnyelse 500 kr/år) har Stående order och order från 250 PV 0 kr frakt.',
            'Enstaka återförsäljarorder under 250 PV kostar 125 kr frakt, så jämför ditt verkliga köpmönster.',
        ],
        'source': 'Transparens · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'Hur påverkar frakt och beställningsfrekvens din årskostnad?\n\n'
            'Vid 12 kundbeställningar per år (60 kr/order via DHL Servicepoint) blir frakten 720 kr/år. '
            'Med återförsäljarregistrering (525 kr år 1, förnyelse 500 kr/år) har Stående order och order från 250 PV 0 kr i frakt, '
            'plus tillgång till återförsäljarprislistan i inloggat läge utan säljkrav.\n\n'
            'Prova din egen beställningsfrekvens i frakt- och literpriskalkylatorn:\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928).'
        ),
        'pin_title': 'Fraktkalkyl: 12 kundordrar (720 kr/år) vs Stående order (0 kr)',
        'pin_desc': 'Jämför årlig kundfrakt (60 kr/order via DHL) mot 0 kr frakt på Stående order och 525 kr startavgift i LevNytts kalkylator.',
        'keywords': 'frakt, kalkylator, budget, neolife, stående order',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'stadning',
        'kicker': 'JÄMFÖRELSE · HUSHÅLLSBUDGET',
        'headline': 'Jämför kostnad per användning, inte prislappen',
        'stat_big': 'Flaska ≠ Literpris',
        'stat_sub': 'En dyrare 1-litersflaska koncentrat kan bli billigare än lågprisspray i längden',
        'bullets': [
            'Steg 1: Kontrollera hur många liter färdig lösning flaskan faktiskt ger.',
            'Steg 2: Dividera inköpspriset med antalet färdiga liter.',
            'Steg 3: Räkna med både vardagsrengöring (1:10) och tyngre smuts (1:3).',
        ],
        'source': 'Konsumentmetod · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'En vanlig fälla i städhyllan är att bara titta på prislappen på flaskan.\n\n'
            'Det enda rättvisa måttet är pris per färdig liter brukslösning. En koncentratflaska som ser dyr ut '
            'vid första anblicken kan landa under 24 kr/liter i färdig sprayflaska.\n\n'
            'Testa dina egna siffror direkt i vår kalkylator:\n{url}'
        ),
        'pin_title': 'Så jämför du verkligt literpris på rengöringsmedel',
        'pin_desc': 'Tre steg för att jämföra koncentrat mot färdigblandad spray utifrån verklig kostnad per användning.',
        'keywords': 'städning, literpris, spara pengar, konsumenttips, rengöring',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'kosttillskott',
        'kicker': 'SVENSKA VILLKOR · GARANTIER & AVTAL',
        'headline': 'Tre trygghetsregler du bör känna till innan du väljer',
        'stat_big': '14 d · 30 d · 12 mån',
        'stat_sub': '100 % nöjd-kund-returrätt för kunder · 30 dagars ångerrätt och 90 % återköp för återförsäljare',
        'bullets': [
            'Kunder har 14 dagars lagstadgad ångerrätt plus NeoLifes 100 % nöjd-kund-returrätt utan årsavgift.',
            'Nya återförsäljare (525 kr år 1 / 500 kr förnyelse) har 30 dagars full ångerrätt och 12 mån. 90 % återköp.',
            'Återförsäljarprislistan visas i inloggat läge eller vid personlig kontakt enligt NeoLifes regelverk.',
        ],
        'source': 'Verifierade svenska villkor (09.2026) · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'Innan man väljer mellan vanligt kundkonto och återförsäljarregistrering är trygghetsvillkoren lika viktiga som priset:\n\n'
            '- Kund: 0 kr årsavgift, 60 kr DHL-frakt, 14 dagars ångerrätt och NeoLifes 100 % nöjd-kund-returrätt.\n'
            '- Återförsäljare: 525 kr år 1 (förnyelse 500 kr/år), 0 kr frakt på Stående order, 30 dagars ångerrätt och 12 månaders 90 % återköpsgaranti.\n'
            '- Inga krav på försäljning eller minimibeställning.\n\n'
            'Se alla villkor, kundpriser per användning och fraktkalkylator utan inloggning:\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928).'
        ),
        'pin_title': 'NeoLife i Sverige: ångerrätt, garantier och avgifter i korthet',
        'pin_desc': 'Öppen sammanställning av kundkonto vs återförsäljare: 525 kr startavgift, fraktregler, 30 dagars ångerrätt och 90 % återköp.',
        'keywords': 'neolife villkor, ångerrätt, garantier, konsumentguide, kalkylator',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'historia',
        'kicker': 'KONSUMENTVAL · INGA SÄLJKRAV',
        'headline': 'De flesta registrerar sig för eget bruk, inte för att sälja',
        'stat_big': '0 kr säljkrav',
        'stat_sub': 'Ingen minimibeställning, inget lagerkrav och 30 dagars ångerrätt',
        'bullets': [
            'Du väljer själv om du bara vill handla för eget bruk med återförsäljarvillkor.',
            'Jämför alltid vanlig kund (0 kr årsavgift, 60 kr DHL-frakt) mot återförsäljare innan du bestämmer dig.',
            'Alla avgifter, fraktregler och returrätt redovisas öppet innan du klickar vidare.',
        ],
        'source': 'Öppen genomgång · LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'Många tror att "återförsäljare" betyder att man måste sälja till vänner eller bygga ett lager.\n\n'
            'I praktiken registrerar sig de flesta enbart för egna regelbundna inköp och fri frakt via Stående order, '
            'helt utan minimibeställning eller försäljningskrav.\n\n'
            'Jämför kundkonto och återförsäljarvillkor öppet i vår guide:\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928). Inga inkomstlöften.'
        ),
        'pin_title': 'Kund vs återförsäljare: jämför avgifter, frakt och villkor',
        'pin_desc': 'Öppen jämförelse av kundkonto och återförsäljarvillkor utan säljkrav eller minimibeställning på LevNytt.',
        'keywords': 'neolife, kund, återförsäljare, villkor, konsumentguide',
    },
    {
        'slug': 'finns-det-billigare-alternativ',
        'board': 'stadning',
        'kicker': 'KALKYLATOR · TESTA SJÄLV',
        'headline': 'Räkna ut verkligt literpris och årsfrakt på 30 sekunder',
        'stat_big': '2 kalkylatorer',
        'stat_sub': 'Kalkylator 1: LDC & Super 10 per färdig liter · Kalkylator 2: Årlig fraktjämförelse',
        'bullets': [
            'Helt gratis verktyg utan konto, e-postkrav eller säljsamtal.',
            'Förifyllda svenska rekommenderade kundpriser (SE 09.2026) som du själv kan justera.',
            'Följ alltid CLP-varningen på etiketten för LDC och Super 10 (ögonirritation).',
        ],
        'source': 'LevNytt.se/finns-det-billigare-alternativ',
        'fb_caption': (
            'Undrar du vad koncentrerade rengöringsmedel och årlig frakt faktiskt kostar för just ditt hushåll?\n\n'
            'På LevNytt finns två öppna kalkylatorer där du själv matar in priser och antal beställningar:\n'
            '1. Verkligt literpris för färdigblandad LDC (1:5) och Super 10 (1:10 / 1:3) - följ alltid etikettens CLP-varning.\n'
            '2. Årlig fraktjämförelse mellan vanliga kundbeställningar (60 kr/order) och Stående order (0 kr frakt).\n\n'
            'Testa direkt utan inloggning:\n{url}\n\n'
            'Oberoende NeoLife-återförsäljare: Jarmo Halonen (Sponsor-ID 41-830928).'
        ),
        'pin_title': 'Kalkylator: räkna ut literpris för koncentrat och årsfrakt',
        'pin_desc': 'Två öppna svenska kalkylatorer på LevNytt.se för att jämföra koncentrat per liter (LDC & Super 10) och årlig fraktkostnad.',
        'keywords': 'kalkylator, literpris, frakt, hushållsekonomi, levnytt',
    },
]


def extract_svg(rel_file: str) -> str:
    txt = (SITE_DIR / rel_file).read_text(encoding='utf-8')
    m = re.search(r'<figure\b[^>]*>.*?(<svg\b.*?</svg>).*?</figure>', txt, re.S | re.I)
    if not m:
        raise RuntimeError(f'No SVG figure found in {rel_file}')
    svg = m.group(1)
    # Prevent Liberation Sans fallback overflow on wide single-line SVG notes (e.g. FTC 2024 bar)
    svg = re.sub(
        r'(<text\b[^>]*font-size=")12\.5("[^>]*>FTC 2024[^<]+</text>)',
        r'\g<1>10.2\g<2>',
        svg,
    )
    # Ensure responsive fit inside card container
    if 'width=' not in svg.split('>')[0]:
        svg = svg.replace('<svg ', '<svg width="100%" height="auto" ', 1)
    return svg


def card_css(width: int, height: int) -> str:
    is_pin = height > width
    pad = '64px 58px' if is_pin else '54px 58px'
    title_sz = '48px' if is_pin else '40px'
    body_sz = '26px' if is_pin else '22px'
    stat_sz = '72px' if is_pin else '64px'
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
      color: #0D2C1E; margin-bottom: 22px;
    }}
    .svg-box {{
      background: #F4EFE4; border: 1.5px solid #D9CFB5; border-radius: 12px;
      padding: 16px; margin: 8px 0 20px;
      display: flex; align-items: center; justify-content: center;
    }}
    .svg-box svg {{ width: 100%; height: auto; max-height: {'560px' if is_pin else '410px'}; display: block; }}
    .takeaway {{
      background: #EEF3EC; border-left: 5px solid #1B4332; border-radius: 8px;
      padding: 20px 24px; font-size: {body_sz}; line-height: 1.45; color: #1A241E;
    }}
    .stat-hero {{
      background: #1B4332; color: #F9F6EF; border-radius: 14px;
      padding: {'36px 32px' if is_pin else '26px 28px'}; margin: 8px 0 22px;
      border-bottom: 5px solid #C9A227;
    }}
    .stat-big {{
      font-family: 'Liberation Serif', Georgia, serif;
      font-size: {stat_sz}; font-weight: 700; color: #E8C870; line-height: 1.08;
      margin-bottom: 10px;
    }}
    .stat-sub {{
      font-size: {'23px' if is_pin else '20px'}; line-height: 1.4; color: #ECE6D6;
    }}
    ul.bullets {{
      list-style: none; display: flex; flex-direction: column; gap: {'20px' if is_pin else '14px'};
      margin: 10px 0 18px;
    }}
    ul.bullets li {{
      background: #FFFFFF; border: 1px solid #E3DBC6; border-left: 5px solid #C9A227;
      border-radius: 10px; padding: {'20px 24px' if is_pin else '16px 20px'};
      font-size: {'24px' if is_pin else '21px'}; line-height: 1.42; color: #1F1D18;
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


def render_card_html(item: dict, day: int, width: int, height: int) -> str:
    css = card_css(width, height)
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
          <div class="brand-sub">Fakta före profit · Oberoende guide</div>
        </div>
      </div>
      <div class="day-pill">Fakta #{day:02d}</div>
    </div>
    <main>{middle}</main>
    <div class="footer">
      <div class="source">{html.escape(item["source"])}</div>
      <div class="url-tag">levnytt.se</div>
    </div>
  </div>
</body></html>"""


def build_schedule() -> list[dict]:
    # Interleave A, B, C across 30 days (Day 1=A1, Day 2=B1, Day 3=C1, ...)
    posts = []
    for i in range(10):
        for kind, src in (('infographic', BATCH_A[i]), ('qa', BATCH_B[i]), ('calculator', BATCH_C[i])):
            day = len(posts) + 1
            pub_date = START_DATE + dt.timedelta(days=day - 1)
            sched_utc = f'{pub_date.isoformat()}T08:00:00.000Z'  # 09:00 CET
            sched_cet = f'{pub_date.isoformat()}T09:00:00+01:00'
            slug = src['slug']
            fb_url = f'{BASE_URL}/{slug}?utm_source=facebook&utm_medium=social&utm_campaign=levnytt-30d-q1&utm_content=day-{day:02d}'
            pin_url = f'{BASE_URL}/{slug}?utm_source=pinterest&utm_medium=social&utm_campaign=levnytt-30d-q1&utm_content=day-{day:02d}'
            board_id, board_name = BOARDS[src['board']]
            item = dict(src)
            item['kind'] = kind
            if kind == 'infographic':
                item['svg'] = extract_svg(src['file'])
            fb_caption = src['fb_caption'].format(url=fb_url)
            # Enforce zero em-dashes policy
            assert '—' not in fb_caption, f'Em-dash found in day {day} fb_caption'
            assert '—' not in src['pin_title'], f'Em-dash found in day {day} pin_title'
            assert '—' not in src['pin_desc'], f'Em-dash found in day {day} pin_desc'
            posts.append({
                'day': day,
                'idempotencyKey': f'levnytt-30d-2026q1-day-{day:02d}-{slug}',
                'kind': kind,
                'slug': slug,
                'scheduleDateUtc': sched_utc,
                'scheduleDateCet': sched_cet,
                'facebook': {
                    'pageId': '1300898706431018',
                    'caption': fb_caption,
                    'link': fb_url,
                    'imageFile': f'facebook/day-{day:02d}.png',
                },
                'pinterest': {
                    'boardId': board_id,
                    'boardName': board_name,
                    'title': src['pin_title'][:100],
                    'description': src['pin_desc'][:500],
                    'link': pin_url,
                    'keywords': src['keywords'],
                    'imageFile': f'pinterest/day-{day:02d}.png',
                },
                '_render': item,
            })
    return posts


def main():
    fb_dir = OUT_DIR / 'facebook'
    pin_dir = OUT_DIR / 'pinterest'
    fb_dir.mkdir(parents=True, exist_ok=True)
    pin_dir.mkdir(parents=True, exist_ok=True)

    posts = build_schedule()
    with sync_playwright() as p:
        env = dict(os.environ)
        env['XDG_CONFIG_HOME'] = '/tmp/ln-chrome-cfg'
        env['XDG_CACHE_HOME'] = '/tmp/ln-chrome-cache'
        Path('/tmp/ln-chrome-cfg').mkdir(parents=True, exist_ok=True)
        Path('/tmp/ln-chrome-cache').mkdir(parents=True, exist_ok=True)
        try:
            browser = p.chromium.launch(headless=True, env=env, args=['--disable-crash-reporter', '--no-sandbox'])
        except Exception:
            browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, env=env, args=['--disable-crash-reporter', '--no-sandbox'])
        page_fb = browser.new_page(viewport={'width': 1080, 'height': 1080})
        page_pin = browser.new_page(viewport={'width': 1000, 'height': 1500})
        try:
            for post in posts:
                day = post['day']
                item = post['_render']
                # Render 1080x1080 Facebook PNG
                page_fb.set_content(render_card_html(item, day, 1080, 1080), wait_until='load')
                fb_out = OUT_DIR / post['facebook']['imageFile']
                page_fb.screenshot(path=str(fb_out), type='png')
                # Render 1000x1500 Pinterest PNG
                page_pin.set_content(render_card_html(item, day, 1000, 1500), wait_until='load')
                pin_out = OUT_DIR / post['pinterest']['imageFile']
                page_pin.screenshot(path=str(pin_out), type='png')
        finally:
            browser.close()

    # Strip internal _render payload before saving JSON queue
    queue = [{k: v for k, v in post.items() if k != '_render'} for post in posts]
    queue_path = OUT_DIR / 'social-queue-30d.json'
    queue_path.write_text(json.dumps({
        'generatedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
        'site': BASE_URL,
        'language': 'sv-SE',
        'totalPosts': len(queue),
        'scheduleWindow': f'{queue[0]["scheduleDateCet"]} .. {queue[-1]["scheduleDateCet"]}',
        'posts': queue,
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    # Write Pinterest Bulk Create CSV
    csv_path = OUT_DIR / 'pinterest-bulk-30d.csv'
    with csv_path.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Title', 'Media File', 'Pinterest board', 'Board ID', 'Description', 'Link', 'Publish date', 'Keywords'])
        for post in queue:
            pin = post['pinterest']
            w.writerow([
                pin['title'],
                str(OUT_DIR / pin['imageFile']),
                pin['boardName'],
                pin['boardId'],
                pin['description'],
                pin['link'],
                post['scheduleDateUtc'],
                pin['keywords'],
            ])

    fb_count = len(list(fb_dir.glob('day-*.png')))
    pin_count = len(list(pin_dir.glob('day-*.png')))
    print(json.dumps({
        'outDir': str(OUT_DIR),
        'posts': len(queue),
        'facebookPngs': fb_count,
        'pinterestPngs': pin_count,
        'queueJson': str(queue_path),
        'pinterestCsv': str(csv_path),
    }, indent=2))


if __name__ == '__main__':
    raise SystemExit('Legacy generic fact-card production retired by Owner 27 Dec. Run levnytt_official_continuous.py --source-topic TOPIC, use suitable official A/B assets unchanged or the approved NotebookLM/original workflow under the editorial standard. Existing approved assets remain available.')
    main()
