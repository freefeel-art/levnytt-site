#!/usr/bin/env python3
"""
LevNytt — Continuous Autonomous Official NeoLife Material Distribution Engine
(Owner directive 2026-12-27: LevNytt – jatkuva kaupallinen tuotanto)

Uses the existing canonical 282-asset inventory:
  /home/Yampales/levnytt-site/research/product-db/neolife-official-resource-registry.json
without re-scanning MyOffice.

Governance: canonical A/B registry first, official files unmodified, Swedish original copy.
Public social captions identify Reklam, LevNytt and the independent distributor.
Priced purchase offers and individual/email marketing retain their own legal information.
January 2027 targets 08:00 knowledge, 12:00 official discovery, 18:00 inspiration.
Keep weekly NotebookLM capacity and use the existing rolling operator; no filler.
Calendar compaction updates original IDs with durable intents and exact readback.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import struct
import subprocess
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

TZ_SE = ZoneInfo('Europe/Stockholm')

LOCATION_ID = 'GSInZxexJyODz5tKWVuH'
USER_ID = 'Nb2SYg5e1r826zp85AU0'
API_BASE = f'https://services.leadconnectorhq.com/social-media-posting/{LOCATION_ID}'
ENV_CB = Path('/home/Yampales/olsp-new/.env.cb')

REGISTRY_PATH = Path('/home/Yampales/levnytt-site/research/product-db/neolife-official-resource-registry.json')
LEVNYTT_ROOT = Path('/home/Yampales/levnytt-site')
OFFICIAL_LIB_DIR = Path('/home/Yampales/profitandprivilege-media/levnytt/neolife-official-library')
STATE_PATH = Path('/home/Yampales/olsp-new/state/levnytt-official-production-state.json')

ACCOUNTS = {
    'facebook': '6595a74f6d5792b1a8c99b3c_GSInZxexJyODz5tKWVuH_1300898706431018_page',
    'instagram': '6b2f24ae8276351a7cc54811_GSInZxexJyODz5tKWVuH_17841425590475948',
    'pinterest': '6b2ca9829037044e96a43003_GSInZxexJyODz5tKWVuH_1151232860905492964_profile',
}

BOARDS = {
    'kosttillskott': ('1151232792187766770', 'NeoLife Kosttillskott'),
    'historia': ('1151232792187766813', 'NeoLife Historia'),
    'vetenskap': ('1151232792187766808', 'Vetenskap & Näring'),
    'livsstil': ('1151232792187766810', 'Hälsosam Livsstil'),
    'stadning': ('1151232792187766803', 'Hållbar Städning'),
    'halsa': ('1151232792188035184', 'LevNytt – Hälsa'),
}

# Curated continuous rotation catalog grounded strictly in verified Class A & Class B IDs
# from the 282-asset registry. Every entry references real registry ID(s), an unmodified official
# visual file, a verified levnytt.se page slug, and compliant Swedish consumer-first framing.
CURATED_OFFICIAL_UNITS = [
    # --- 1. Viralliset sosiaalisen median kuvat (Class A: MO-183 / MO-182) ---
    {
        'unitKey': 'official-ig-acidophilus',
        'pillar': 'social_image',
        'registryIds': ['MO-183', 'MO-001', 'LBL-001'],
        'topicGroup': 'acidophilus',
        'title': 'NeoLife Acidophilus Plus: 5 miljarder mjölksyrabakterier och enterisk beläggning',
        'levnyttSlug': 'neolife-acidophilus-plus',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/instagram/Product Images Instagram/IG Acidophilus.png',
        'imageBase': 'official_lib',
        'body': (
            'NeoLife Acidophilus Plus innehåller fem dokumenterade stammar av mjölksyrabakterier i en kapsel '
            'med enterisk beläggning som är framtagen för att skydda bakterierna genom magsäcken. '
            'På LevNytt går vi igenom exakt innehåll, dosering enligt den officiella svenska produktetiketten '
            'och aktuellt kundpris så att du kan bedöma om produkten passar din vardag.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #AcidophilusPlus #Tarmflora #KunskapFöreFörsäljning',
    },
    {
        'unitKey': 'official-ig-ultra-hydrating-serum',
        'pillar': 'social_image',
        'registryIds': ['MO-183', 'MO-046', 'MO-188'],
        'topicGroup': 'nutriance_organic',
        'title': 'Nutriance Certified Organic Ultra Hydrating Serum och Ecocert COSMOS',
        'levnyttSlug': 'personlig-vard',
        'boardKey': 'livsstil',
        'imageRel': 'unpacked/instagram/Product Images Instagram/IG Ultra Hydrating serum.png',
        'imageBase': 'official_lib',
        'body': (
            'Nutriance Certified Organic Ultra Hydrating Serum är certifierat enligt Ecocert COSMOS Organic '
            '(certifikat nr 173386/12/202612080856, giltigt till 2028-03-31) och bygger på marina växtextrakt. '
            'På LevNytt hittar du svensk produktöversikt, fullständig INCI-information från officiell etikett '
            'och vår sakliga guide om vad COSMOS-certifiering faktiskt innebär.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #NutrianceOrganic #COSMOSOrganic #Hudvård',
    },
    {
        'unitKey': 'official-ig-vitamin-c',
        'pillar': 'social_image',
        'registryIds': ['MO-183', 'MO-002', 'MO-043'],
        'topicGroup': 'vitamin_c',
        'title': 'C-vitamin i två format: NeoLife All C och Sustained Release Vitamin C',
        'levnyttSlug': 'neolife-all-c',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/instagram/Product Images Instagram/IG Vitamin C.png',
        'imageBase': 'official_lib',
        'body': (
            'Vitamin C bidrar till immunsystemets normala funktion och till att skydda cellerna mot oxidativ stress. '
            'I NeoLifes svenska sortiment finns både tuggtabletten All C och Sustained Release Vitamin C med gradvis frisättning. '
            'På LevNytt ser du skillnaderna i innehåll, dosering enligt svensk etikett och aktuellt kundpris.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #VitaminC #Kosttillskott #FörståFörst',
    },
    {
        'unitKey': 'official-ig-daily-trio',
        'pillar': 'social_image',
        'registryIds': ['MO-183', 'MO-035', 'MO-001', 'MO-043'],
        'topicGroup': 'omega3_trio',
        'title': 'Basrutin med fokus på etikett: Vitamin C, Acidophilus Plus och Omega-3 Plus',
        'levnyttSlug': 'neolife-omega-3-plus',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/instagram/Product Images Instagram/IG Vit C, Acidophilus, Salmon oil.png',
        'imageBase': 'official_lib',
        'body': (
            'Mat först, och tillskott först när det finns ett tydligt behov. '
            'Här ser du tre av NeoLifes mest efterfrågade basprodukter i officiell produktbild: Vitamin C, '
            'Acidophilus Plus och Omega-3 Plus (EPA och DHA bidrar till hjärtats normala funktion vid 250 mg dagligt intag). '
            'Läs vår oberoende genomgång av etiketter, dagsdoser och kundpriser på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Omega3Plus #MatFörst #Kosttillskott',
    },
    {
        'unitKey': 'official-ig-aloe-vera-drink',
        'pillar': 'social_image',
        'registryIds': ['MO-183', 'MO-004'],
        'topicGroup': 'aloe_vera_plus',
        'title': 'NeoLife Aloe Vera Plus: växtbaserad dryck med kamomill och grönt te',
        'levnyttSlug': 'aloe-vera-gel-hud-ansikte',
        'boardKey': 'livsstil',
        'imageRel': 'unpacked/instagram/Product Images Instagram/IG Aloe vera drink.png',
        'imageBase': 'official_lib',
        'body': (
            'NeoLife skiljer tydligt mellan Aloe Vera Plus (dryck med aloe vera, grönt te och örter) och '
            'Nutriance Aloe Vera Gel för utvärtes hudvård. '
            'Se officiella produktfakta, ingredienser enligt svensk etikett och vår sakliga konsumentguide på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #AloeVeraPlus #Vardagsvanor #FörståFörst',
    },

    # --- 2. Tuote-esittelyt & asiakasflyerit (Class A: MO-197..213, MO-170..173, MO-191) ---
    {
        'unitKey': 'official-flyer-creatine',
        'pillar': 'product_flyer',
        'registryIds': ['MO-202', 'MO-014'],
        'topicGroup': 'creatine_official',
        'title': 'Officiellt produktblad: NeoLife Creatine (kreatinmonohydrat)',
        'levnyttSlug': 'kreatin',
        'boardKey': 'kosttillskott',
        'imageRel': 'images/products/creatine.webp',
        'imageBase': 'site',
        'preferFbZipMatch': ['creatine', 'kreatin'],
        'officialDocUrl': 'https://neolifemedia.com/ne/market/se/productinformation/flyersbrochures/creatine-flyer-se.pdf',
        'body': (
            'Kreatin ökar den fysiska prestationen vid upprepad kraftansträngning i samband med kortvarig och högintensiv träning '
            '(den gynnsamma effekten uppnås vid ett dagligt intag av 3 g kreatin). '
            'På LevNytt går vi igenom både forskning och NeoLifes officiella produktblad och svenska etikett '
            'så att du får hela bilden före beslut.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Kreatin #TräningOchNäring #KunskapFöreFörsäljning',
    },
    {
        'unitKey': 'official-flyer-elevate',
        'pillar': 'product_flyer',
        'registryIds': ['MO-203', 'MO-016'],
        'topicGroup': 'elevate',
        'title': 'NeoLife Elevate: officiellt produktblad, innehåll och koffeininformation',
        'levnyttSlug': 'neolife-elevate',
        'boardKey': 'kosttillskott',
        'imageRel': 'images/elevate.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://neolifemedia.com/ne/market/se/productinformation/flyersbrochures/elevate-flyer-se.pdf',
        'body': (
            'NeoLife Elevate kombinerar bland annat B-vitaminer, koffein från naturliga källor och växtextrakt i portionspåsar. '
            'Observera alltid etikettens tydliga märkning om koffeininnehåll (rekommenderas ej för barn och gravida). '
            'På LevNytt ser du svensk innehållsdeklaration, officiellt produktblad och aktuellt kundpris.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #NeoLifeElevate #Energi #FörståFörst',
    },
    {
        'unitKey': 'official-flyer-golden-brochure',
        'pillar': 'product_flyer',
        'registryIds': ['MO-182', 'MO-197', 'MO-042', 'MO-027'],
        'topicGroup': 'golden_homecare',
        'title': 'Officiell broschyr: Golden Super 10 och LDC rengöringskoncentrat',
        'levnyttSlug': 'golden-home-care',
        'boardKey': 'stadning',
        'imageRel': 'unpacked/facebook/Product Images Facebook/Super 10.png',
        'imageBase': 'official_lib',
        'officialDocUrl': 'https://neolifemedia.com/ne/market/se/productinformation/flyersbrochures/home-care-brochure-11-2019-se.pdf',
        'body': (
            'Golden Super 10 (spädning 1:10 för vardagsrengöring eller 1:3 för grov smuts) och LDC (1:5) är högkoncentrerade '
            'rengöringsmedel som räcker länge när de doseras rätt. '
            'Säkerhet enligt svensk etikett (CLP): Varning, orsakar allvarlig ögonirritation (H319; LDC även hudirritation H315), förvaras oåtkomligt för barn. '
            'Se fullständig spädningstabell, kostnad per liter och officiell broschyr på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #GoldenHomeCare #Super10 #HållbarStädning',
    },
    {
        'unitKey': 'official-card-pro-vitality',
        'pillar': 'product_flyer',
        'registryIds': ['MO-173', 'MO-036'],
        'topicGroup': 'pro_vitality',
        'title': 'Produktkort & Snabba fakta: NeoLife Pro Vitality+',
        'levnyttSlug': 'neolife-pro-vitality',
        'boardKey': 'kosttillskott',
        'imageRel': 'images/pro-vitality.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://neolifemedia.com/ne/market/se/salestools/nutritionals/provitality-sample-card-a5-se.pdf',
        'body': (
            'NeoLife Pro Vitality+ samlar fyra dagliga kapslar och tabletter i 30 färdiga portionspåsar: '
            'Tre-en-en spannmålskoncentrat, Carotenoid Complex, Omega-3 Plus och Essential Vitamin & Mineral Complex. '
            'På LevNytt hittar du det officiella produktkortet, svensk produktetikett, dagspris och saklig forskningsbakgrund.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #ProVitality #Kosttillskott #FörståFörst',
    },
    {
        'unitKey': 'official-card-shake-bar-tea',
        'pillar': 'product_flyer',
        'registryIds': ['MO-171', 'MO-170', 'MO-172', 'MO-205'],
        'topicGroup': 'weight_management',
        'title': 'Daglig näring och viktkontroll: NeoLifeShake, NeoLifeBar och NeoLifeTea',
        'levnyttSlug': 'neolife-shake-bar-tea',
        'boardKey': 'livsstil',
        'imageRel': 'images/shake-bar-tea.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://neolifemedia.com/ne/market/se/productinformation/flyersbrochures/daily-nutrition-weight-management-se.pdf',
        'body': (
            'Protein bidrar till att öka och bibehålla muskelmassa. NeoLifeShake, NeoLifeBar och NeoLifeTea används av många '
            'som praktiska komplement till en balanserad vardagskost. '
            'På LevNytt går vi igenom näringsvärden, portionspriser, ingredienser från svenska etiketter och officiella produktkort.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #NeoLifeShake #Viktkontroll #Protein',
    },
    {
        'unitKey': 'official-catalog-pricelist',
        'pillar': 'product_flyer',
        'registryIds': ['MO-191', 'MO-052'],
        'topicGroup': 'catalog_pricelist',
        'title': 'Uppdaterad svensk Produktkatalog och Kundprislista för NeoLife',
        'levnyttSlug': 'finns-det-billigare-alternativ',
        'boardKey': 'halsa',
        'imageRel': 'images/neolife.png',
        'imageBase': 'site',
        'officialDocUrl': 'https://neolifemedia.com/ne/market/se/businessandproductliterature/product-catalog-se.pdf',
        'body': (
            'Vill du jämföra hela NeoLifes svenska sortiment med transparenta kundpriser? '
            'På LevNytt hittar du både uppdaterad svensk produktkatalog, officiell kundprislista och vår kostnadskalkylator '
            'där du i lugn och ro kan jämföra kostnad per användning.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Kundprislista #Transparens #FörståFörst',
    },

    # --- 3. Snabba fakta (Class B + Class A svensk etikett) ---
    {
        'unitKey': 'official-fastfacts-carotenoid',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-182', 'MO-009'],
        'topicGroup': 'carotenoid',
        'title': 'Snabba fakta: NeoLife Carotenoid Complex och karotenoider från hela livsmedel',
        'levnyttSlug': 'neolife-carotenoid-complex',
        'boardKey': 'vetenskap',
        'imageRel': 'unpacked/facebook/Product Images Facebook/FB Cartenoid Complex.png',
        'imageBase': 'official_lib',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/CarotenoidComplex/label.pdf',
        'body': (
            'Carotenoid Complex innehåller fettlösliga karotenoider utvunna ur tomater, morötter, spenat, röd paprika, '
            'jordgubbar, aprikoser och persikor. Vitamin A bidrar till immunsystemets normala funktion och till att bibehålla normal synförmåga. '
            'På LevNytt separerar vi tydligt allmän näringsforskning från produktfakta och visar hela den svenska etiketten.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #CarotenoidComplex #Karotenoider #Vetenskap',
    },
    {
        'unitKey': 'official-fastfacts-coq10',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-182', 'MO-013', 'MO-119'],
        'topicGroup': 'coq10',
        'title': 'Snabba fakta & produktvideo: NeoLife CoQ10 (100 mg ubikinon)',
        'levnyttSlug': 'neolife-coq10',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/facebook/Product Images Facebook/FB Q10.png',
        'imageBase': 'official_lib',
        'officialDocUrl': 'https://www.neolifemedia.com/ne/market/se/video/product/coq10-se.mp4',
        'body': (
            'NeoLife CoQ10 innehåller 100 mg naturligt framställt koenzym Q10 per rekommenderad dagsdos tillsammans med '
            'växtbaserade polyfenoler och L-cystein enligt svensk etikett. '
            'På LevNytt kan du läsa vår sakliga produktgenomgång, se den officiella svenska produktvideon och kontrollera etiketten.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #CoQ10 #Cellenergi #Kosttillskott',
    },
    {
        'unitKey': 'official-fastfacts-tre-en-en',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-045'],
        'topicGroup': 'tre_en_en',
        'title': 'Snabba fakta: NeoLife Tre-en-en spannmålskoncentrat sedan 1958',
        'levnyttSlug': 'neolife-tre-en-en',
        'boardKey': 'historia',
        'imageRel': 'images/neolife-tre-en-en.png',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/TreEnEn/label.pdf',
        'body': (
            'Tre-en-en var en av NeoLifes tidigaste produkter och innehåller lipider och steroler utvunna ur vete, ris och soja. '
            'På LevNytt förklarar vi sakligt vad växtbaserade lipider och steroler är, hur cellmembran fungerar '
            'och visar exakt svensk produktetikett och kundpris.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #TreEnEn #NeoLifeHistoria #Cellmembran',
    },
    {
        'unitKey': 'official-fastfacts-kalmag',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-182', 'MO-026'],
        'topicGroup': 'kalmag',
        'title': 'Snabba fakta: NeoLife Kal-Mag Plus D (kalcium, magnesium och vitamin D3)',
        'levnyttSlug': 'neolife-kalmag-plus-d',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/facebook/Product Images Facebook/Kal, mag.png',
        'imageBase': 'official_lib',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/KalMagPlusVitaminD/label.pdf',
        'body': (
            'Kalcium, magnesium och vitamin D bidrar alla till att bibehålla normal benstomme och normal muskelfunktion. '
            'NeoLife Kal-Mag Plus D kombinerar dessa i ett 2:1-förhållande mellan kalcium och magnesium. '
            'Se fullständig näringstabell, dagsdosering och kundpris på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #KalMagPlusD #Kalcium #Magnesium #VitaminD',
    },
    {
        'unitKey': 'official-fastfacts-formula-iv',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-182', 'MO-021', 'MO-020'],
        'topicGroup': 'formula_iv',
        'title': 'Snabba fakta: NeoLife Formula IV och Formula IV Plus (med eller utan järn)',
        'levnyttSlug': 'neolife-formula-iv',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/facebook/Product Images Facebook/Formula IV.png',
        'imageBase': 'official_lib',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/FormulaIV/label.pdf',
        'body': (
            'Formula IV kombinerar vitaminer, mineraler och Tre-en-en spannmålskoncentrat. '
            'För dig som inte behöver extra järn finns Formula IV Plus helt utan järn. '
            'På LevNytt jämför vi båda varianterna mot den officiella svenska etiketten så att du väljer efter eget behov.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #FormulaIV #Multivitamin #FörståFörst',
    },
    {
        'unitKey': 'official-fastfacts-garlic-allium',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-023'],
        'topicGroup': 'garlic_allium',
        'title': 'Snabba fakta: NeoLife Garlic Allium Complex med riktad frisättning',
        'levnyttSlug': 'neolife-garlic-allium-complex',
        'boardKey': 'kosttillskott',
        'imageRel': 'images/garlic-allium-complex.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/GarlicAllium/label.pdf',
        'body': (
            'NeoLife Garlic Allium Complex innehåller extrakt från lökväxter (vitlök, gul lök, gräslök och purjolök) '
            'samt rosmarin i tabletter utformade för att lösas upp först i tarmen. '
            'Läs fullständig ingredienslista, dosering och aktuell svensk prisinformation på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #GarlicAllium #Växtbaserat #Kosttillskott',
    },
    {
        'unitKey': 'official-fastfacts-cruciferous',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-015'],
        'topicGroup': 'cruciferous',
        'title': 'Snabba fakta: NeoLife Cruciferous Plus från korsblommiga grönsaker',
        'levnyttSlug': 'neolife-cruciferous-plus',
        'boardKey': 'vetenskap',
        'imageRel': 'images/cruciferous-plus.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/CruciferousPlus/label.pdf',
        'body': (
            'Korsblommiga grönsaker som broccoli, rädisa, grönkål, svart senap och vattenkrasse ingår i en varierad kost. '
            'NeoLife Cruciferous Plus är ett växtbaserat komplement med fytonäringsämnen från dessa råvaror plus vitamin E '
            'som bidrar till att skydda cellerna mot oxidativ stress. Läs mer på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #CruciferousPlus #Grönsaker #MatFörst',
    },
    {
        'unitKey': 'official-fastfacts-flavonoid',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-019'],
        'topicGroup': 'flavonoid',
        'title': 'Snabba fakta: NeoLife Flavonoid Complex med polyfenoler och vitamin C',
        'levnyttSlug': 'neolife-flavonoid-complex',
        'boardKey': 'vetenskap',
        'imageRel': 'images/flavonoid-complex.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/Flavonoid/label.pdf',
        'body': (
            'Flavonoider är vattenlösliga växtämnen som finns naturligt i bär, citrusfrukter och grönt te. '
            'NeoLife Flavonoid Complex innehåller koncentrat från tranbär, grönkål, grönt te, rödbeta, fläderbär, '
            'hallon, blåbär och druvor samt vitamin C. Läs hela genomgången på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #FlavonoidComplex #Antioxidanter #Vetenskap',
    },
    {
        'unitKey': 'official-fastfacts-botanical-balance',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-008'],
        'topicGroup': 'botanical_balance',
        'title': 'Snabba fakta: NeoLife Botanical Balance med krom, kanel och gurkmeja',
        'levnyttSlug': 'neolife-botanical-balance',
        'boardKey': 'kosttillskott',
        'imageRel': 'images/botanical-balance.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/BotanicalBalance/label.pdf',
        'body': (
            'Krom bidrar till att bibehålla normala blodsockernivåer och till normal omsättning av makronäringsämnen. '
            'NeoLife Botanical Balance kombinerar krom med kanel, kurkumin från gurkmeja och alfa-liponsyra enligt svensk etikett. '
            'Läs hela produktgenomgången och viktiga försiktighetsråd på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #BotanicalBalance #Krom #Kosttillskott',
    },
    {
        'unitKey': 'official-fastfacts-betaguard',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-006'],
        'topicGroup': 'betaguard',
        'title': 'Snabba fakta: NeoLife Betaguard framtagen av toxikologen dr Arthur Furst',
        'levnyttSlug': 'neolife-betaguard',
        'boardKey': 'vetenskap',
        'imageRel': 'images/betaguard.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/BetaGuard/label.pdf',
        'body': (
            'Betaguard formulerades ursprungligen av NeoLifes SAB-grundare dr Arthur Furst och innehåller bland annat '
            'vitamin C, vitamin E, zink och selen som bidrar till att skydda cellerna mot oxidativ stress. '
            'På LevNytt ser du exakt svensk innehållsdeklaration, historik och aktuellt kundpris.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Betaguard #SAB #ArthurFurst',
    },
    {
        'unitKey': 'official-fastfacts-upbeet',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-182', 'MO-048'],
        'topicGroup': 'upbeet',
        'title': 'Snabba fakta: NeoLife UpBeet med rödbetsjuicepulver och C-vitamin',
        'levnyttSlug': 'neolife-upbeet',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/facebook/Product Images Facebook/Upbeet.png',
        'imageBase': 'official_lib',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/UpBeet/label.pdf',
        'body': (
            'NeoLife UpBeet är ett dryckespulver baserat på koncentrerat rödbetsjuicepulver och vitamin C, '
            'som bidrar till att minska trötthet och utmattning samt till normal energiomsättning. '
            'På LevNytt går vi igenom innehåll, nitratfakta och aktuellt kundpris.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #UpBeet #Rödbeta #Träning',
    },
    {
        'unitKey': 'official-fastfacts-resp-x',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-039', 'MO-141'],
        'topicGroup': 'resp_x',
        'title': 'Snabba fakta & video: NeoLife Resp-X med växtextrakt och vitamin C',
        'levnyttSlug': 'neolife-resp-x',
        'boardKey': 'kosttillskott',
        'imageRel': 'images/resp-x.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3.us-west-1.amazonaws.com/static.neolife.com/market/se/product/RespX/label.pdf',
        'body': (
            'NeoLife Resp-X innehåller en kombination av pepparrot, timjan, isop, bockhornsklöver, magnesium och vitamin C. '
            'Vitamin C bidrar till immunsystemets normala funktion. '
            'Se fullständig ingredienslista från den svenska etiketten och vår genomgång på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #RespX #Örter #Kosttillskott',
    },
    {
        'unitKey': 'official-fastfacts-vita-squares',
        'pillar': 'snabba_fakta',
        'registryIds': ['MO-050'],
        'topicGroup': 'vita_squares',
        'title': 'Snabba fakta: NeoLife Vita-Squares tuggtabletter för barn och vuxna',
        'levnyttSlug': 'neolife-vita-squares',
        'boardKey': 'kosttillskott',
        'imageRel': 'images/neolife-vita-squares.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://s3-us-west-1.amazonaws.com/static.neolife.com/market/se/product/VitaSquares/label.pdf',
        'body': (
            'Vita-Squares är tuggtabletter med 18 vitaminer och mineraler samt Tre-en-en spannmålskoncentrat, '
            'utan konstgjorda färgämnen eller konserveringsmedel. '
            'På LevNytt kan du granska den fullständiga svenska näringsdeklarationen och åldersanpassad dosering.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #VitaSquares #Familj #Multivitamin',
    },

    # --- 4. Tuotevideot (Class A: MO-120, MO-138, MO-151, MO-152, MO-124, MO-125, MO-135) ---
    {
        'unitKey': 'official-video-vegan-d',
        'pillar': 'product_video',
        'registryIds': ['MO-182', 'MO-120', 'MO-213', 'MO-049'],
        'topicGroup': 'vegan_d_video',
        'title': 'Officiell svensk video: D-vitaminförsvar med NeoLife Vegan D',
        'levnyttSlug': 'neolife-vegan-d',
        'boardKey': 'kosttillskott',
        'imageRel': 'unpacked/facebook/Product Images Facebook/Vitamin D.png',
        'imageBase': 'official_lib',
        'officialDocUrl': 'https://youtu.be/cwHyGwzsJko',
        'body': (
            'Vitamin D bidrar till immunsystemets normala funktion och till att bibehålla normal benstomme och normal muskelfunktion. '
            'NeoLife Vegan D kombinerar helt växtbaserat vitamin D3 från renlav och vitamin D2 från champinjoner (10 µg per tablett). '
            'Se den officiella svenska produktvideon (https://youtu.be/cwHyGwzsJko) och läs vår faktakollade produktgenomgång på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #VeganD #Dvitamin #Vinterhälsa',
    },
    {
        'unitKey': 'official-video-nutriance-organic',
        'pillar': 'product_video',
        'registryIds': ['MO-138', 'MO-188'],
        'topicGroup': 'nutriance_video',
        'title': 'Officiell svensk introduktion: Nutriance Certified Organic hudvård',
        'levnyttSlug': 'ekologisk-hudvard-cosmos-guide',
        'boardKey': 'livsstil',
        'imageRel': 'images/neolife-nutriance.png',
        'imageBase': 'site',
        'officialDocUrl': 'https://www.neolifemedia.com/ne/market/se/video/product/nutriance-organic-intro-se.mp4',
        'body': (
            'Vad krävs egentligen för att en hudvårdsserie ska få kallas COSMOS Organic? '
            'De 9 produkterna i Nutriance Certified Organic är tredjepartscertifierade av Ecocert (giltigt till 2028-03-31). '
            'Se vår svenska COSMOS-guide på LevNytt och den officiella introduktionsvideon från NeoLife.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #NutrianceOrganic #EkologiskHudvård #COSMOS',
    },
    {
        'unitKey': 'official-video-vfm-nutrition',
        'pillar': 'product_video',
        'registryIds': ['MO-152', 'MO-052'],
        'topicGroup': 'vfm_nutrition',
        'title': 'Officiell svensk video: Value For Money – näring och kostnad per dag',
        'levnyttSlug': 'finns-det-billigare-alternativ',
        'boardKey': 'halsa',
        'imageRel': 'images/sparkalkylator.png',
        'imageBase': 'site',
        'officialDocUrl': 'https://www.neolifemedia.com/ne/market/se/video/product/vfm-nutrition-se-subs.mp4',
        'body': (
            'Hur jämför man egentligen priset på kosttillskott på ett rättvist sätt? '
            'I NeoLifes officiella svenska video Value For Money – Nutrition presenteras hur produkterna är tänkta att räcka per dagsdos. '
            'Priserna i videon gäller vid inspelningstillfället. För aktuella priser, se NeoLifes gällande prislista och vår jämförelse på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #PrisJämförelse #Kosttillskott #FörståFörst',
    },
    {
        'unitKey': 'official-video-protein',
        'pillar': 'product_video',
        'registryIds': ['MO-125', 'MO-033'],
        'topicGroup': 'protein_video',
        'title': 'Officiell svensk video: Kroppssammansättning och fördelarna med protein',
        'levnyttSlug': 'proteinpulver-och-proteintillskott',
        'boardKey': 'vetenskap',
        'imageRel': 'images/neolifeshake1.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://youtu.be/i89ywaSOroo',
        'body': (
            'Protein bidrar till att bibehålla och öka muskelmassa och spelar en central roll för kroppssammansättningen genom hela livet. '
            'Se NeoLifes officiella svenska video om protein (https://youtu.be/i89ywaSOroo) och läs vår evidensbaserade guide '
            'om proteinbehov, aminosyror och NeoLifeShake på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Protein #Muskelmassa #Näring',
    },

    # --- 5. Lifestyle Magazine & News You Can Use & SAB / Vetenskap (Class B) ---
    {
        'unitKey': 'official-sab-vetenskap',
        'pillar': 'science_sab',
        'registryIds': ['MO-121', 'MO-074'],
        'topicGroup': 'sab_science',
        'title': 'NeoLifes Scientific Advisory Board (SAB): så granskar du forskningen bakom kosttillskott',
        'levnyttSlug': 'neolife-vetenskap',
        'boardKey': 'vetenskap',
        'imageRel': 'images/arthurfurst.png',
        'imageBase': 'site',
        'body': (
            'Sedan 1976 har NeoLifes Scientific Advisory Board (SAB), ursprungligen grundat av toxikologen dr Arthur Furst, '
            'arbetat med produktutveckling och vetenskapliga publikationer. '
            'På LevNytt redovisar vi öppet tre tydliga evidensnivåer: allmän näringsforskning, ingrediensforskning och '
            'publicerade produktstudier med exakta källor så att du själv kan värdera metodik och underlag.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #ScientificAdvisoryBoard #Vetenskap #Evidens',
    },
    {
        'unitKey': 'official-nycu-omega-cell',
        'pillar': 'news_you_can_use',
        'registryIds': ['MO-182', 'MO-078', 'MO-035'],
        'topicGroup': 'nycu_science',
        'title': 'News You Can Use & forskningstema: fettsyror, cellmembran och omega-3 i vardagen',
        'levnyttSlug': 'omega-3-komplett-evidensbaserad-guide',
        'boardKey': 'vetenskap',
        'imageRel': 'unpacked/facebook/Product Images Facebook/Omega 3.png',
        'imageBase': 'official_lib',
        'body': (
            'I NeoLifes vetenskapliga nyhetsbrev News You Can Use lyfts regelbundet studier om kost, fettsyror och vardagshälsa. '
            'På LevNytt går vi vidare till primärkällorna (Livsmedelsverket, EFSA och publicerade studier) för att förklara '
            'skillnaden mellan ALA, EPA och DHA samt hur du läser en omega-3-etikett kritiskt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #NewsYouCanUse #Omega3 #Forskning',
    },
    {
        'unitKey': 'official-lifestyle-2025',
        'pillar': 'lifestyle',
        'registryIds': ['MO-073', 'MO-204'],
        'topicGroup': 'lifestyle_mag',
        'title': 'Lifestyle & Från jord till bord: vardagsvanor, spårbarhet och hållbara val',
        'levnyttSlug': 'neolife-hallbarhet',
        'boardKey': 'livsstil',
        'imageRel': 'images/neolife-history.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://neolifemedia.com/ne/market/se/lifestylemagazine/lifestyle-2025-se.pdf',
        'body': (
            'I NeoLifes Lifestyle Magazine och broschyren Från jord till bord beskrivs arbetet med råvaruval, '
            'kvalitetskontroll och långsiktiga vardagsvanor. '
            'På LevNytt sätter vi påståenden i tydlig svensk kontext och redovisar både styrkor och begränsningar '
            'utan grönmålning eller överdrifter.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Lifestyle #Hållbarhet #Vardagsvanor',
    },

    # --- 6. NeoLifen historia (Class A: MO-128, MO-135) ---
    {
        'unitKey': 'official-history-1958',
        'pillar': 'history',
        'registryIds': ['MO-128', 'MO-135'],
        'topicGroup': 'neolife_history',
        'title': 'NeoLifen historia sedan 1958: från GNLD till NeoLife och NeoLife Cares',
        'levnyttSlug': 'neolife-historia',
        'boardKey': 'historia',
        'imageRel': 'images/neolife-history.jpg',
        'imageBase': 'site',
        'officialDocUrl': 'https://youtu.be/KSjLZvuXX4g',
        'body': (
            'NeoLife grundades 1958 (tidigare känt som GNLD i Sverige) och har funnits i mer än 65 år på över 50 marknader. '
            'Se den officiella svenska videon NeoLife-skillnaden (https://youtu.be/KSjLZvuXX4g) och läs vår faktabaserade '
            'genomgång av företagets historia, milstolpar och transparens på LevNytt.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #NeoLifeHistoria #GNLD #1958',
    },

    # --- 7. Kuluttajille soveltuvat liiketoimintamahdollisuuden esittelyt (Class A: MO-163 / MO-127 / MO-156) ---
    {
        'unitKey': 'official-opp-produkter',
        'pillar': 'opportunity_consumer',
        'registryIds': ['MO-163', 'MO-127'],
        'topicGroup': 'opp_products',
        'title': 'Dela affärsmöjligheten: produkter i fokus och ärlig kalkyl kring 525 kr registrering',
        'levnyttSlug': 'lonar-sig-525-kr-registrering-neolife',
        'boardKey': 'historia',
        'imageRel': 'unpacked/setting-the-scene-se/setting-the-scene-se/6-produkter-i-världsklass-se.jpg',
        'imageBase': 'official_lib',
        'isOpportunity': True,
        'body': (
            'Funderar du på skillnaden mellan att handla som vanlig kund och att registrera sig som återförsäljare (525 kr år 1)? '
            'På LevNytt har vi byggt en enkel, ärlig konsumentkalkylator som även talar om när det är billigare och tryggare '
            'att stanna som vanlig kund med 100 % nöjd-kund-returrätt. '
            'Eventuella intäkter i direktförsäljning beror alltid på eget arbete och försäljning; inga inkomstgarantier.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Direktförsäljning #FörståFörst #Transparens',
    },
    {
        'unitKey': 'official-opp-gemenskap',
        'pillar': 'opportunity_consumer',
        'registryIds': ['MO-163', 'MO-156'],
        'topicGroup': 'opp_community',
        'title': 'Hur fungerar NeoLifes affärsmodell och gemenskap i praktiken?',
        'levnyttSlug': 'neolife-affarsmojlighet',
        'boardKey': 'historia',
        'imageRel': 'unpacked/setting-the-scene-se/setting-the-scene-se/3-gemenskap-se.jpg',
        'imageBase': 'official_lib',
        'isOpportunity': True,
        'body': (
            'Direktförsäljning väcker ofta många frågor. På LevNytt går vi igenom hur NeoLifes modell faktiskt fungerar '
            'i Sverige, vilka regler Direct Selling Sweden och Konsumentverket ställer, samt vad som krävs i tid och arbete. '
            'Förstå först, bestäm sedan. Inga inkomstgarantier; resultat beror helt på egen insats och försäljning.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #Affärsmöjlighet #Direktförsäljning #KunskapFöreFörsäljning',
    },
    {
        'unitKey': 'official-opp-mentorskap',
        'pillar': 'opportunity_consumer',
        'registryIds': ['MO-163', 'MO-190'],
        'topicGroup': 'opp_mentorship',
        'title': 'Stöd, utbildning och realistiska förväntningar i direktförsäljning',
        'levnyttSlug': 'direktforsaljning-fakta',
        'boardKey': 'historia',
        'imageRel': 'unpacked/setting-the-scene-se/setting-the-scene-se/4-mentorskap-se.jpg',
        'imageBase': 'official_lib',
        'isOpportunity': True,
        'body': (
            'Skillnaden mellan seriös direktförsäljning och olagliga pyramidspel ligger i att värdet kommer från verkliga '
            'produkter till verkliga kunder, tydliga returvillkor och öppna kostnader. '
            'Läs vår faktagranskade guide om direktförsäljning på LevNytt. '
            'Inga inkomstgarantier; eventuella intäkter bygger alltid på faktisk produktförsäljning och eget arbete.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #DirektförsäljningFakta #FörståFörst #Transparens',
    },
    {
        'unitKey': 'official-opp-flexibilitet',
        'pillar': 'opportunity_consumer',
        'registryIds': ['MO-163', 'MO-162'],
        'topicGroup': 'opp_flexibility',
        'title': 'Flexibilitet i din egen takt: vad kostar starten och vad ingår?',
        'levnyttSlug': 'neolife-sverige-arlig-genomgang',
        'boardKey': 'historia',
        'imageRel': 'unpacked/setting-the-scene-se/setting-the-scene-se/8-flexibilitet-frihet-se.jpg',
        'imageBase': 'official_lib',
        'isOpportunity': True,
        'body': (
            'Vill du ha en neutral och ärlig genomgång av NeoLife i Sverige med produktutbud, startkostnad (525 kr Basic Kit), '
            'förnyelseavgift (500 kr/år) och returrätt? '
            'Läs vår kompletta genomgång på LevNytt innan du tar ställning. '
            'Inga inkomstgarantier; resultat beror alltid på egen försäljning och insats.'
        ),
        'tags': '#LevNytt #NeoLifeSverige #ÄrligGenomgång #FörståFörst #Direktförsäljning',
    },
]


def load_cb_token() -> str:
    for line in ENV_CB.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^\s*CB_API_TOKEN\s*=\s*(.+?)\s*$', line)
        if m:
            return m.group(1).strip().strip('"').strip("'")
    raise RuntimeError('CB_API_TOKEN missing in .env.cb')


def load_registry() -> dict[str, dict]:
    data = json.loads(REGISTRY_PATH.read_text(encoding='utf-8'))
    return {r['id']: r for r in data.get('resources', [])}


def source_preflight(topic: str) -> list[dict]:
    """Existing registry only. Internal sources may inform research, never public assets."""
    words = [w for w in re.split(r"[^\w]+", topic.lower()) if len(w) >= 3]
    aliases = {'kreatin': 'creatine', 'vetenskap': 'science', 'hudvård': 'nutriance'}
    words += [aliases[w] for w in list(words) if w in aliases]
    found = []
    for r in load_registry().values():
        hay = ' '.join(str(r.get(k, '')) for k in ('name','category','description','url')).lower()
        if any(w in hay for w in words):
            found.append({**r, 'publicAssetEligible': r.get('classification') in ('A','B'),
                          'sourceUse': 'Verify current label; distinguish manufacturer facts, ingredient science and finished-product studies.'})
    return found


def january_capacity(day: dt.date) -> int:
    # February is an evaluation decision, not an automatic extension of this experiment.
    return 3 if dt.date(2027,1,1) <= day <= dt.date(2027,1,31) else 2


def validate_unit_compliance(unit: dict, registry_by_id: dict[str, dict]) -> list[str]:
    """Fail-closed compliance validator: enforces A/B only, zero C/D, valid levnytt.se page, no em-dash."""
    errs = []
    reg_ids = unit.get('registryIds') or []
    if not reg_ids:
        errs.append('missing_registryIds')
    for rid in reg_ids:
        item = registry_by_id.get(rid)
        if not item:
            errs.append(f'unknown_registry_id:{rid}')
            continue
        cls = item.get('classification')
        if cls not in ('A', 'B'):
            errs.append(f'forbidden_class:{rid}:{cls}')
    slug = unit.get('levnyttSlug', '')
    html_file = LEVNYTT_ROOT / f'{slug}.html'
    if not html_file.is_file():
        errs.append(f'missing_levnytt_page:{slug}.html')
    if '—' in unit.get('title', '') or '—' in unit.get('body', ''):
        errs.append('em_dash_forbidden')
    return errs


def read_image_dimensions(path: Path) -> tuple[int, int] | None:
    """Read PNG, JPEG, or WebP dimensions from file header without external dependencies."""
    try:
        with path.open('rb') as f:
            head = f.read(32)
            if head[:8] == b'\x89PNG\r\n\x1a\n' and len(head) >= 24:
                w, h = struct.unpack('>II', head[16:24])
                return int(w), int(h)
            if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
                chunk = head[12:16]
                if chunk == b'VP8 ' and len(head) >= 30:
                    w = struct.unpack('<H', head[26:28])[0] & 0x3FFF
                    h = struct.unpack('<H', head[28:30])[0] & 0x3FFF
                    return int(w), int(h)
                if chunk == b'VP8L' and len(head) >= 25:
                    b0, b1, b2, b3 = head[21:25]
                    w = 1 + (((b1 & 0x3F) << 8) | b0)
                    h = 1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
                    return int(w), int(h)
                if chunk == b'VP8X' and len(head) >= 30:
                    w = 1 + int.from_bytes(head[24:27], 'little')
                    h = 1 + int.from_bytes(head[27:30], 'little')
                    return int(w), int(h)
            if head[:2] == b'\xff\xd8':
                f.seek(2)
                while True:
                    byte = f.read(1)
                    if not byte:
                        break
                    if byte != b'\xff':
                        continue
                    marker = f.read(1)
                    while marker == b'\xff':
                        marker = f.read(1)
                    if marker in (b'\xc0', b'\xc1', b'\xc2', b'\xc3', b'\xc5', b'\xc6', b'\xc7', b'\xc9', b'\xca', b'\xcb', b'\xcd', b'\xce', b'\xcf'):
                        f.read(3)
                        h, w = struct.unpack('>HH', f.read(4))
                        return int(w), int(h)
                    length_bytes = f.read(2)
                    if len(length_bytes) < 2:
                        break
                    seg_len = struct.unpack('>H', length_bytes)[0]
                    f.seek(seg_len - 2, os.SEEK_CUR)
    except Exception:
        return None
    return None


def resolve_unit_image(unit: dict) -> Path | None:
    # Check if FB official unpacked folder has a matching unmodified product image when preferred
    fb_dir = OFFICIAL_LIB_DIR / 'unpacked' / 'facebook'
    if unit.get('preferFbZipMatch') and fb_dir.is_dir():
        keywords = [k.lower() for k in unit['preferFbZipMatch']]
        for p in sorted(fb_dir.rglob('*')):
            if not p.is_file() or '__MACOSX' in p.parts:
                continue
            if p.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
                continue
            low = p.name.lower()
            if any(k in low for k in keywords):
                return p
    base = OFFICIAL_LIB_DIR if unit.get('imageBase') == 'official_lib' else LEVNYTT_ROOT
    candidate = base / unit['imageRel']
    if candidate.is_file():
        return candidate
    # Fallback Unicode normalization search (macOS NFD filenames in ZIPs)
    if candidate.parent.is_dir():
        import unicodedata
        target_nfc = unicodedata.normalize('NFC', candidate.name)
        for p in candidate.parent.iterdir():
            if unicodedata.normalize('NFC', p.name) == target_nfc:
                return p
    return None


def is_instagram_compatible(img_path: Path) -> bool:
    # Instagram Graph API accepts JPEG/PNG (not WebP) within 0.8..1.91 aspect ratio
    if img_path.suffix.lower() not in ('.png', '.jpg', '.jpeg'):
        return False
    dims = read_image_dimensions(img_path)
    if not dims:
        return False
    w, h = dims
    if w < 320 or h < 320:
        return False
    ratio = w / h
    return 0.8 <= ratio <= 1.91


def build_channel_copy(unit: dict, channel: str) -> dict:
    url_base = f"https://levnytt.se/{unit['levnyttSlug']}"
    utm = f"utm_source={channel}&utm_medium=social&utm_campaign=neolife_official"
    dest_url = f"{url_base}?{utm}"
    doc_line = f"Officiellt NeoLife-material: {unit['officialDocUrl']}" if unit.get('officialDocUrl') else ''

    # Sanitize any accidental em-dash
    title = unit['title'].replace('—', '-')
    body = unit['body'].replace('—', '-')

    if channel == 'facebook':
        lines = [
            'Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen, Sponsor-ID 41-830928).',
            '',
            title,
            '',
            body,
            '',
            f'Läs hela guiden på LevNytt: {dest_url}',
            doc_line,
            '',
            'Förstå först. Bestäm sedan.',
        ]
        return {'summary': '\n'.join(l for l in lines if l is not None).replace('\n\n\n', '\n\n').strip()}

    if channel == 'instagram':
        lines = [
            'Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen, Sponsor-ID 41-830928).',
            '',
            title,
            '',
            body,
            '',
            f'Läs hela guiden: {dest_url}',
            doc_line,
            '',
            'Förstå först. Bestäm sedan.',
            unit.get('tags', '#LevNytt #NeoLifeSverige #FörståFörst'),
        ]
        return {'summary': '\n'.join(l for l in lines if l).strip()[:2150]}

    # Pinterest
    board_id, board_name = BOARDS[unit['boardKey']]
    desc = (
        f"Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen). {body} "
        f"Förstå först. Bestäm sedan."
    )[:495]
    return {
        'summary': desc,
        'title': title[:100],
        'link': dest_url,
        'boardId': board_id,
        'boardName': board_name,
    }


def api_post(token: str, path: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        f'{API_BASE}{path}',
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Authorization': f'Bearer {token}',
            'Version': '2021-07-28',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        txt = e.read().decode('utf-8', 'replace')
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, {'raw': txt[:300]}


def list_live_posts(token: str, post_type: str = 'scheduled') -> dict[str, list[dict]]:
    id_to_ch = {v: k for k, v in ACCOUNTS.items()}
    out: dict[str, list[dict]] = {'facebook': [], 'instagram': [], 'pinterest': []}
    skip = 0
    seen = set()
    while skip < 10000:
        code, j = api_post(token, '/posts/list', {
            'type': post_type,
            'skip': str(skip),
            'limit': '50',
            'includeUsers': 'true',
        })
        if code not in (200, 201):
            raise RuntimeError(f'posts/list ({post_type}) failed ({code}): {j}')
        batch = j.get('results', {}).get('posts') or j.get('posts') or []
        for p in batch:
            if p['_id'] in seen:
                continue
            seen.add(p['_id'])
            for a in (p.get('accountIds') or []):
                if a in id_to_ch:
                    out[id_to_ch[a]].append(p)
        if len(batch) < 50:
            break
        skip += 40
        time.sleep(0.12)
    else:
        raise RuntimeError('Calendar pagination incomplete')
    if post_type == 'scheduled':
        known = {r.get('postId') for r in load_state().get('scheduledPosts',{}).values()}
        if (JANUARY_RECEIPTS/'all-scheduled-before.json').exists():
            known.update(p['_id'] for p in json.loads((JANUARY_RECEIPTS/'all-scheduled-before.json').read_text()) if any(a in id_to_ch for a in p.get('accountIds',[])))
        for pid in known-seen-{None}:
            p=extract_post(planner_request(token,'GET','/posts/'+pid))
            if p.get('status')=='scheduled' and not p.get('deleted'):
                for a in p.get('accountIds',[]):
                    if a in id_to_ch:
                        out[id_to_ch[a]].append(p)
    return out


def upload_media(token: str, local_path: Path, remote_name: str) -> dict:
    """Upload unmodified media via curl with quoted -F path (handles commas/spaces & Cloudflare UA)."""
    ext = local_path.suffix.lower()
    mime = 'image/png' if ext == '.png' else 'image/webp' if ext == '.webp' else 'image/jpeg'
    escaped_path = str(local_path).replace('\\', '\\\\').replace('"', '\\"')
    proc = subprocess.run([
        'curl', '-sS', '-w', '\nHTTP_CODE:%{http_code}',
        '-X', 'POST', 'https://services.leadconnectorhq.com/medias/upload-file',
        '-H', f'Authorization: Bearer {token}',
        '-H', 'Version: 2021-07-28',
        '-F', f'file=@"{escaped_path}";type={mime};filename={remote_name}',
        '-F', f'name={remote_name}',
    ], capture_output=True, text=True, timeout=45)
    out = proc.stdout.strip()
    m = re.search(r'\nHTTP_CODE:(\d+)$', out)
    code = int(m.group(1)) if m else 0
    body = out[:m.start()] if m else out
    if code not in (200, 201):
        raise RuntimeError(f'Media upload failed ({code}) for {remote_name}: {body[:220]}')
    j = json.loads(body)
    if not j.get('url'):
        raise RuntimeError(f'Media upload missing url for {remote_name}: {body[:220]}')
    return {'fileId': j.get('fileId'), 'url': j['url'], 'mime': mime}


def load_state(path: Path = STATE_PATH) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding='utf-8'))
    return {
        'schemaVersion': 1,
        'policy': 'owner-2026-12-27-levnytt-continuous-official-production',
        'rotationCursor': {'facebook': 0, 'instagram': 0, 'pinterest': 0},
        'mediaUploads': {},
        'scheduledPosts': {},
        'lastRunAt': None,
        'lastRunStockholmDate': None,
        'calendarSnapshot': {},
        'errors': [],
    }


def save_state(state: dict, path: Path = STATE_PATH) -> None:
    state['updatedAt'] = dt.datetime.now(dt.timezone.utc).isoformat()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def stockholm_slot_to_utc_iso(date_obj: dt.date, hour: int, minute: int) -> str:
    local_dt = dt.datetime(date_obj.year, date_obj.month, date_obj.day, hour, minute, tzinfo=TZ_SE)
    return local_dt.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def plan_slots_for_horizon(
    live_scheduled: dict[str, list[dict]],
    state: dict,
    start_date_se: dt.date,
    horizon_days: int,
    now_utc: dt.datetime,
) -> list[dict]:
    """Official-discovery window only; original knowledge/inspiration stay with content operator.
    Two-day lead for ordinary production; January may be prepared without filling all pillars.
    Noon remains open if an event is within 90 minutes. Count all live posts, including originals.
    """
    planned = []
    minimum = now_utc + dt.timedelta(minutes=45)
    for channel, posts in live_scheduled.items():
        by_day = defaultdict(list)
        for p in posts:
            stamp = dt.datetime.fromisoformat(p['scheduleDate'].replace('Z','+00:00'))
            by_day[stamp.astimezone(TZ_SE).date()].append((stamp,p))
        for offset in range(horizon_days):
            day = start_date_se + dt.timedelta(days=offset)
            # Do not lock February's experiment decision in advance.
            if day > dt.date(2027,1,31):
                continue
            existing = by_day[day]
            if len(existing) >= january_capacity(day):
                continue
            stamp = dt.datetime.combine(day,dt.time(12),tzinfo=TZ_SE).astimezone(dt.timezone.utc)
            if stamp < minimum or any(abs((stamp-s).total_seconds()) < 5400 for s,_ in existing):
                continue
            # Explicit future reservations are honored by this existing engine.
            held = state.get('notebooklmReservedSlots',{}).get(channel,[])
            if f'{day.isoformat()}T12:00' in held:
                continue
            planned.append({'channel':channel,'day':day.isoformat(),
                            'scheduleDateUtc':stockholm_slot_to_utc_iso(day,12,0),
                            'scheduleDateSe':f'{day.isoformat()} 12:00 Europe/Stockholm',
                            'existingSummariesOnDay':' '.join(p.get('summary','').lower() for _,p in existing)})
    return planned


def build_calendar_coverage_summary(live_scheduled: dict[str, list[dict]], live_published: dict[str, list[dict]], today_se: dt.date) -> dict:
    summary = {'todaySe': today_se.isoformat(), 'channels': {}}
    for ch in ('facebook', 'instagram', 'pinterest'):
        sched = live_scheduled.get(ch, [])
        pub = live_published.get(ch, [])
        dates = []
        next_14d_counts = defaultdict(int)
        for p in sched:
            sd = p.get('scheduleDate') or ''
            if len(sd) < 16:
                continue
            try:
                d_se = dt.datetime.fromisoformat(sd.replace('Z', '+00:00')).astimezone(TZ_SE).date()
                dates.append(d_se)
                if 0 <= (d_se - today_se).days < 14:
                    next_14d_counts[d_se.isoformat()] += 1
            except Exception:
                pass
        days_covered_14 = sum(1 for i in range(14) if next_14d_counts[(today_se + dt.timedelta(days=i)).isoformat()] > 0)
        total_14 = sum(next_14d_counts.values())
        summary['channels'][ch] = {
            'scheduledTotal': len(sched),
            'publishedTotal': len(pub),
            'furthestScheduledDateSe': max(dates).isoformat() if dates else None,
            'next14dPosts': total_14,
            'next14dDaysCovered': days_covered_14,
            'next14dAvgPerDay': round(total_14 / 14.0, 2),
        }
    return summary


def canonical_media(post):
    return [(x.get('url'),x.get('type')) for x in post.get('media',[])]


def verify_created_post(post, payload):
    for key in ('accountIds','summary','scheduleDate','status','type'):
        if post.get(key)!=payload.get(key):
            raise RuntimeError('Publication readback mismatch: '+key)
    if canonical_media(post)!=canonical_media(payload):
        raise RuntimeError('Publication readback mismatch: media')
    if payload.get('pinterestPostDetails'):
        for key in ('title','link','pinterestBoards'):
            if post.get('pinterestPostDetails',{}).get(key)!=payload['pinterestPostDetails'].get(key):
                raise RuntimeError('Publication readback mismatch: pinterest '+key)


def recover_publication_intents(token, state, state_path, live):
    """An absent response never permits another create. Reconcile native ID or exact live match."""
    for key,intent in state.get('publicationIntents',{}).items():
        if intent['state']=='VERIFIED':
            continue
        payload=intent['payload']
        if intent.get('postId'):
            matches=[extract_post(planner_request(token,'GET','/posts/'+intent['postId']))]
        else:
            matches=[p for rows in live.values() for p in rows
                     if p.get('accountIds')==payload['accountIds'] and p.get('summary')==payload['summary']
                     and p.get('scheduleDate')==payload['scheduleDate'] and canonical_media(p)==canonical_media(payload)]
            matches=list({p['_id']:p for p in matches}.values())
        if len(matches)!=1:
            raise RuntimeError('Unresolved publication intent, automatic retry held: '+key)
        post=matches[0];verify_created_post(post,payload)
        intent.update(state='VERIFIED',postId=post['_id'])
        state['scheduledPosts'][key]={**intent['record'],'postId':post['_id']}
        save_state(state,state_path)


def create_verified_once(token, key, payload, record, state, state_path):
    if key in state.get('publicationIntents',{}):
        raise RuntimeError('Publication intent already exists; reconcile before retry: '+key)
    intent={'state':'INTENT','createdAt':dt.datetime.now(dt.timezone.utc).isoformat(),
            'payload':payload,'record':record}
    state.setdefault('publicationIntents',{})[key]=intent
    save_state(state,state_path)
    try:
        code,response=api_post(token,'/posts',payload)
        if code not in (200,201):
            raise RuntimeError('Publication rejected with HTTP '+str(code))
        post=extract_post(response);pid=post.get('_id') or post.get('id')
        if not pid:
            raise RuntimeError('Accepted publication has no native ID')
        intent['postId']=pid;save_state(state,state_path)
        native=extract_post(planner_request(token,'GET','/posts/'+pid))
        verify_created_post(native,payload)
        intent['state']='VERIFIED';state['scheduledPosts'][key]={**record,'postId':pid}
        save_state(state,state_path)
        return pid
    except Exception:
        intent['state']='UNCERTAIN';save_state(state,state_path)
        raise


def january_visibility_snapshot(live_scheduled, live_published, state):
    """Current native evidence in the existing state, segmented by source; never inferred sales."""
    channels={}
    for ch in ACCOUNTS:
        scheduled=[p for p in live_scheduled[ch] if p.get('scheduleDate','').startswith('2027-01')]
        published=[p for p in live_published[ch] if str(p.get('publishedAt') or p.get('scheduleDate','')).startswith('2027-01')]
        used={dt.datetime.fromisoformat(p['scheduleDate'].replace('Z','+00:00')).astimezone(TZ_SE).strftime('%Y-%m-%dT%H:%M') for p in scheduled}
        reserve=[s for s in state.get('notebooklmReservedSlots',{}).get(ch,[]) if s not in used]
        channels[ch]={'januaryScheduled':len(scheduled),'januaryPublishedVerified':len(published),
                      'sourceDistribution':dict(__import__('collections').Counter(content_origin(p) for p in scheduled)),
                      'reservedNotebooklmWindowsFree':reserve,
                      'metrics':{k:'NOT VERIFIED' for k in ('reach','impressions','videoViews','watchTime','followers','followerGrowth','saves','websiteClicks','organicSearchClicks','customers','registrations')}}
        for name,field in [('likes','like'),('shares','share'),('comments','comment')]:
            values=[p.get('insights',{}).get(field) for p in published]
            channels[ch]['metrics'][name]=sum(values) if values and all(isinstance(v,(int,float)) for v in values) else 'NOT VERIFIED'
    return {'verifiedAt':dt.datetime.now(dt.timezone.utc).isoformat(),'period':'2027-01',
            'phase':'preparation' if dt.datetime.now(TZ_SE).date()<dt.date(2027,1,1) else 'measurement',
            'channels':channels}

def run_cycle(apply: bool = False, horizon_days: int = 14, max_new: int = 18, state_path: Path = STATE_PATH, start_date: dt.date | None = None) -> dict:
    registry_by_id = load_registry()
    # Validate all curated units fail-closed against the 282-asset registry & live HTML files
    valid_units = []
    validation_errors = {}
    for u in CURATED_OFFICIAL_UNITS:
        errs = validate_unit_compliance(u, registry_by_id)
        img = resolve_unit_image(u)
        if not img:
            errs.append(f"missing_image:{u.get('imageRel')}")
        if errs:
            validation_errors[u['unitKey']] = errs
        else:
            valid_units.append((u, img))

    if not valid_units:
        raise RuntimeError(f'No valid official units available: {validation_errors}')

    token = load_cb_token()
    state = load_state(state_path)
    if state.get('calendarMigration',{}).get('state') == 'owner_paused':
        return {'state':'owner_paused','reason':state['calendarMigration']['reason'],'calendarMigration':state['calendarMigration']}
    now_utc = dt.datetime.now(dt.timezone.utc)
    today_se = now_utc.astimezone(TZ_SE).date()

    live_sched_before = list_live_posts(token, 'scheduled')
    live_pub_before = list_live_posts(token, 'published')
    if apply:
        recover_publication_intents(token,state,state_path,live_sched_before)

    open_slots = plan_slots_for_horizon(live_sched_before, state, max(today_se, start_date or today_se), horizon_days, now_utc)
    # Interleave channels fairly so Instagram, Facebook, and Pinterest all advance evenly
    by_ch_slots = defaultdict(list)
    for s in open_slots:
        by_ch_slots[s['channel']].append(s)
    interleaved_slots = []
    max_len = max((len(v) for v in by_ch_slots.values()), default=0)
    for i in range(max_len):
        for ch in ('instagram', 'facebook', 'pinterest'):
            if i < len(by_ch_slots[ch]):
                interleaved_slots.append(by_ch_slots[ch][i])

    # Track recently used units per channel to avoid repeating the same material before full rotation
    used_units_by_ch = defaultdict(set)
    for key, rec in (state.get('scheduledPosts') or {}).items():
        if rec.get('channel') and rec.get('unitKey'):
            used_units_by_ch[rec['channel']].add(rec['unitKey'])

    planned_actions = []
    scheduled_now = []
    errors = []

    for slot in interleaved_slots:
        if len(planned_actions) >= max_new:
            break
        ch = slot['channel']
        cursor = int(state['rotationCursor'].get(ch, 0))
        chosen = None
        # Reset rotation cycle for a channel once all compatible units have been distributed
        compat_units = [
            (u, img) for (u, img) in valid_units
            if (ch != 'instagram' or is_instagram_compatible(img))
        ]
        if all(u['unitKey'] in used_units_by_ch[ch] for (u, _) in compat_units):
            used_units_by_ch[ch].clear()

        for step in range(len(compat_units)):
            idx = (cursor + step) % len(compat_units)
            u, img = compat_units[idx]
            if any(rec.get('channel') == ch and rec.get('unitKey') == u['unitKey'] and abs((dt.date.fromisoformat(slot['day']) - dt.date.fromisoformat(rec['day'])).days) < 21 for rec in state.get('scheduledPosts',{}).values() if rec.get('day')):
                continue
            if u['unitKey'] in used_units_by_ch[ch]:
                continue
            # Avoid topic collision with an existing post already scheduled on the same day
            topic_words = [w for w in u['topicGroup'].split('_') if len(w) >= 4]
            if any(w in slot['existingSummariesOnDay'] for w in topic_words):
                continue
            chosen = (u, img, (idx + 1) % len(compat_units))
            break

        if not chosen:
            continue

        u, img_path, next_cursor = chosen
        copy_data = build_channel_copy(u, ch)
        action_key = f"official-{ch}-{slot['day']}-{u['unitKey']}"

        if action_key in state['scheduledPosts']:
            continue

        action_preview = {
            'actionKey': action_key,
            'channel': ch,
            'day': slot['day'],
            'scheduleDateUtc': slot['scheduleDateUtc'],
            'scheduleDateSe': slot['scheduleDateSe'],
            'unitKey': u['unitKey'],
            'pillar': u['pillar'],
            'registryIds': u['registryIds'],
            'levnyttUrl': f"https://levnytt.se/{u['levnyttSlug']}",
            'imageFile': str(img_path),
            'title': u['title'],
        }
        planned_actions.append(action_preview)
        used_units_by_ch[ch].add(u['unitKey'])

        if not apply:
            continue

        # Upload unmodified official image once and reuse CB media URL
        media_cache_key = str(img_path)
        if media_cache_key not in state['mediaUploads']:
            safe_stem = re.sub(r'[^a-zA-Z0-9._-]+', '-', img_path.name)
            remote_name = f"levnytt-official-{safe_stem}"
            state['mediaUploads'][media_cache_key] = upload_media(token, img_path, remote_name)
            save_state(state, state_path)
            time.sleep(0.2)
        media_info = state['mediaUploads'][media_cache_key]

        payload = {
            'accountIds': [ACCOUNTS[ch]],
            'summary': copy_data['summary'],
            'media': [{'url': media_info['url'], 'type': media_info['mime']}],
            'status': 'scheduled',
            'scheduleDate': slot['scheduleDateUtc'],
            'type': 'post',
            'userId': USER_ID,
        }
        if ch == 'pinterest':
            payload['pinterestPostDetails'] = {
                'title': copy_data['title'],
                'link': copy_data['link'],
                'pinterestBoards': [{'accountId': ACCOUNTS['pinterest'], 'boards': [copy_data['boardId']]}],
            }

        record = {
            'channel':ch,'day':slot['day'],'unitKey':u['unitKey'],'pillar':u['pillar'],
            'registryIds':u['registryIds'],'levnyttSlug':u['levnyttSlug'],
            'scheduleDateUtc':slot['scheduleDateUtc'],'scheduleDateSe':slot['scheduleDateSe'],
            'mediaUrl':media_info['url'],'status':'scheduled',
            'createdAt':dt.datetime.now(dt.timezone.utc).isoformat(),
        }
        post_id=create_verified_once(token,action_key,payload,record,state,state_path)
        state['rotationCursor'][ch]=next_cursor
        scheduled_now.append({**action_preview,'postId':post_id})
        save_state(state,state_path)
        print('VERIFIED_NEW',ch,post_id,slot['day'],flush=True)
        time.sleep(0.25)

    # Independent live verification readback after mutations
    live_sched_after = list_live_posts(token, 'scheduled') if (apply and scheduled_now) else live_sched_before
    coverage = build_calendar_coverage_summary(live_sched_after, live_pub_before, today_se)

    state['lastRunAt'] = dt.datetime.now(dt.timezone.utc).isoformat()
    state['lastRunStockholmDate'] = today_se.isoformat()
    state['calendarSnapshot'] = coverage
    state['validOfficialUnitsCount'] = len(valid_units)
    state['januaryVisibility'] = january_visibility_snapshot(live_sched_after,live_pub_before,state)
    if apply:
        save_state(state, state_path)

    return {
        'runAt': state['lastRunAt'],
        'apply': apply,
        'horizonDays': horizon_days,
        'validOfficialUnits': len(valid_units),
        'validationErrors': validation_errors,
        'openSlotsFound': len(open_slots),
        'plannedCount': len(planned_actions),
        'scheduledNowCount': len(scheduled_now),
        'scheduledNow': scheduled_now,
        'plannedPreview': planned_actions if not apply else [],
        'errors': errors,
        'calendarCoverage': coverage,
    }


# Owner-authorized compaction of the existing Social Planner, not a parallel scheduler.
JANUARY_RECEIPTS = Path('/home/Yampales/profitandprivilege-media/levnytt-social-30d-2026-12/calendar-optimization-2026-12-27')
SERIES_SLUGS = ['du-gor-det-redan','vart-gar-dina-pengar','varfor-rekommenderar-vi',
                'anvandning-fore-forsaljning','vad-betyder-100-pv','kraften-i-duplicering',
                'ett-foretag-utan-eget-lager','tre-satt-att-vara-med','larande-har-ingen-aldersgrans',
                'forsta-forst-bestam-sedan']


def series_identity(post: dict) -> tuple[int, str] | None:
    names = ' '.join(x.get('url','').rsplit('/',1)[-1] for x in post.get('media',[])).lower()
    for i,slug in enumerate(SERIES_SLUGS,1):
        if slug in names:
            return i, ('reel' if '-reel.mp4' in names else 'cover' if 'kansikuva' in names else 'main')
    return None


def post_topic(post: dict) -> str:
    names = ' '.join(x.get('url','').rsplit('/',1)[-1] for x in post.get('media',[])).lower()
    series = series_identity(post)
    if series:
        return f'series-{series[0]}'
    for key,words in {
        'creatine':['kreatin','creatine'], 'zinc':['zink','zinc'],
        'vitamin-d':['dk2','vitamin-d','d-vitamin','vegan-d'],
        'magnesium':['magnesium','kal-mag'], 'omega3':['omega3','omega-3','salmon-oil'],
        'homecare':['super10','super-10','rengoring','ren-vardag','home-care'],
        'fiber':['fiber','kostfiber'], 'nutriance':['nutriance','serum'],
    }.items():
        if any(w in names for w in words):
            return key
    return str(post.get('_id') or post.get('id'))


def content_origin(post: dict) -> str:
    names = ' '.join(x.get('url','') for x in post.get('media',[])).lower()
    if 'levnytt-event-' in names:
        return 'public_event'
    if 'levnytt-official-' in names or 'levnytt-biz-' in names:
        # Part 1 is NotebookLM, despite the old remote filename.
        return 'notebooklm' if series_identity(post) else 'official'
    if series_identity(post) or any(x in names for x in ['-nlm-','-notebook-','-approved-','-fiber-']):
        return 'notebooklm'
    return 'other_original'


def social_summary(post: dict) -> str:
    """Remove only known public-social boilerplate. Priced offers require manual classification."""
    text = post.get('summary','')
    # This migration handles ordinary public educational/event copy, not email or DMs.
    if re.search(r'(?i)\b(köp nu|beställ nu|erbjudande|kampanjpris)\b',text) and re.search(r'\d\s*(kr|SEK)\b',text):
        return text
    text = re.sub(r'(?:Avsändare:\s*)?Jarmo Halonen, Segersjovagen 2, 14761 Uttran, Sweden\.?', '', text)
    text = re.sub(r'Segersjovagen 2, 14761 Uttran, Sweden\.?', '', text)
    text = re.sub(r'(?i)(?:Avfölj (?:sidan|@levnytt\.se) om du inte vill se fler uppdateringar\.?|Du kan sluta följa när du vill\.?)', '', text)
    text = re.sub(r'\n[ \t]+\n','\n\n',text)
    text = re.sub(r'\n{3,}','\n\n',text).strip()
    # Existing educational pins without the commercial sender receive the same clear start.
    if not text.lower().startswith('reklam'):
        text = 'Reklam: LevNytt, oberoende NeoLife-återförsäljare (Jarmo Halonen). ' + text
    elif 'LevNytt' not in text.split('\n')[0] and 'LevNytt' not in text[:100]:
        text = text.replace('Reklam · Oberoende','Reklam: LevNytt · Oberoende',1).replace('Reklam (Oberoende','Reklam: LevNytt (Oberoende',1)
    return text


def plan_january_calendar(all_posts: list[dict]) -> dict:
    """Deterministic original-ID plan, preserving events and December appointments.
    Three weekly windows stay free after the first short week. Every series main/reel
    is in January, at least two days between a FB main and its reel, and strict order.
    Overflow evergreen media stay scheduled in February, not deleted or duplicated.
    """
    plans, reserved = {}, {}
    for ch,aid in ACCOUNTS.items():
        ps = [p for p in all_posts if aid in p.get('accountIds',[])]
        occupied,topics = {}, defaultdict(set)
        # Tue/Thu/Sun: a flexible evening, or morning when the series occupies that evening.
        series_slots = {}
        for p in ps:
            ident = series_identity(p)
            if ident:
                part,variant = ident
                day = 1 + (part-1)*3 + (2 if ch=='facebook' and variant=='reel' else 0)
                series_slots[p['_id']] = (dt.date(2027,1,day),18)
        held=set()
        for n in range(4,32):
            day=dt.date(2027,1,n)
            if day.weekday() in (1,3,6):
                hour=8 if (day,18) in series_slots.values() else 18
                held.add((day,hour))
        reserved[ch]=[f'{d}T{h:02d}:00' for d,h in sorted(held)]
        def place(p,day,hour,reason,fixed=None):
            stamp=fixed or stockholm_slot_to_utc_iso(day,hour,0)
            pid=p['_id']
            if stamp in occupied:raise RuntimeError('calendar collision '+stamp)
            occupied[stamp]=pid;topics[day].add(post_topic(p))
            plans[pid]={'postId':pid,'channel':ch,'before':p['scheduleDate'],
                        'scheduleDate':stamp,'summary':social_summary(p),'reason':reason,
                        'origin':content_origin(p),'series':series_identity(p)}
        for p in ps:
            local=dt.datetime.fromisoformat(p['scheduleDate'].replace('Z','+00:00')).astimezone(TZ_SE)
            if local.date()<dt.date(2027,1,1) or content_origin(p)=='public_event':
                place(p,local.date(),local.hour,'preserve December/event',p['scheduleDate'])
        for p in ps:
            if p['_id'] in series_slots:
                d,h=series_slots[p['_id']];place(p,d,h,'January Del 1–10 sequence')
        remaining=[p for p in ps if p['_id'] not in plans]
        # Existing official assets own noon; other editorial visuals use knowledge/inspiration.
        def priority(p):
            return (0 if content_origin(p)=='official' else 1 if content_origin(p)=='notebooklm' else 2,p['scheduleDate'],p['_id'])
        for p in sorted(remaining,key=priority):
            original=dt.datetime.fromisoformat(p['scheduleDate'].replace('Z','+00:00')).astimezone(TZ_SE)
            origin=content_origin(p)
            names=' '.join(x['url'] for x in p.get('media',[])).lower()
            is_inspiration=any(str(x.get('type','')).startswith('video') for x in p.get('media',[])) or '-mlm' in names or '20261224' in names or 'comic' in names or 'deck' in names
            # Old personal-development queue uses these filenames.
            is_inspiration = is_inspiration or ('-nlm-' not in names and origin=='other_original' and original.hour>=16)
            hour=12 if origin=='official' else 18 if is_inspiration else 8
            # Preserve topic pacing, but pull later assets into January when possible.
            preferred=min(max(original.day if original.month==1 else 1,1),31)
            days=list(range(preferred,32))+list(range(1,preferred))
            found=None
            for n in days:
                d=dt.date(2027,1,n);stamp=stockholm_slot_to_utc_iso(d,hour,0)
                count=sum(1 for s in occupied if dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(TZ_SE).date()==d)
                if (d,hour) in held or stamp in occupied or post_topic(p) in topics[d] or count>=3:
                    continue
                # Avoid two opportunity messages on a series day.
                if origin=='official' and 'levnytt-biz-' in names and any(k.startswith('series-') for k in topics[d]):
                    continue
                found=(d,hour);break
            if found is None:
                for n in range(28):
                    d=dt.date(2027,2,1)+dt.timedelta(days=n)
                    stamp=stockholm_slot_to_utc_iso(d,hour,0)
                    if stamp not in occupied and post_topic(p) not in topics[d]:found=(d,hour);break
            if found is None:raise RuntimeError('No safe slot for '+p['_id'])
            place(p,*found,'pillar window; preserve approved media and weekly flexibility')
    return {'policy':'owner-20261227-january-visibility','posts':plans,'notebooklmReservedSlots':reserved}


def planner_request(token: str, method: str, path: str, payload=None) -> dict:
    req=urllib.request.Request(API_BASE+path,data=None if payload is None else json.dumps(payload).encode(),
                               headers={'Authorization':f'Bearer {token}','Version':'2021-07-28','Content-Type':'application/json'},method=method)
    try:
        with urllib.request.urlopen(req,timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        detail=e.read().decode('utf-8','replace')
        raise RuntimeError(f'Planner HTTP {e.code}: {detail[:1000]}') from None


def extract_post(response: dict) -> dict:
    return response.get('results',{}).get('post') or response.get('post') or response


def post_payload(p: dict) -> dict:
    fields=['accountIds','summary','media','status','scheduleDate','type','instagramPostDetails',
            'facebookPostDetails','pinterestPostDetails','ogTagsDetails']
    out={k:p[k] for k in fields if k in p and p[k] is not None}
    out['userId']=USER_ID
    return out


def compact_january(apply: bool = False) -> dict:
    """One-off authorized migration using the existing planner, original IDs and receipts."""
    root=JANUARY_RECEIPTS
    baseline=json.loads((root/'all-scheduled-before.json').read_text())
    plan_path=root/'january-plan.json'
    plan=json.loads(plan_path.read_text()) if plan_path.exists() else plan_january_calendar(baseline)
    if not plan_path.exists():
        plan_path.write_text(json.dumps(plan,ensure_ascii=False,indent=2))
    if not apply:
        return {'apply':False,'planned':len(plan['posts']),'moves':sum(x['before']!=x['scheduleDate'] for x in plan['posts'].values()),'receiptDir':str(root)}
    token=load_cb_token()
    path=root/'mutation-receipt.json'
    receipt=json.loads(path.read_text()) if path.exists() else {'intents':{},'startedAt':dt.datetime.now(dt.timezone.utc).isoformat()}
    def save():
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(receipt,ensure_ascii=False,indent=2));tmp.replace(path)
    for old in baseline:
        pid=old['_id'];want=plan['posts'].get(pid)
        if not want:continue
        if want['before']==want['scheduleDate'] and want['summary']==old.get('summary',''):continue
        current=extract_post(planner_request(token,'GET','/posts/'+pid))
        payload=post_payload(current);payload.update(scheduleDate=want['scheduleDate'],summary=want['summary'])
        # Reconcile a previous uncertain PUT before any retry; preserve all unrelated metadata.
        if current.get('scheduleDate')==want['scheduleDate'] and current.get('summary')==want['summary']:
            receipt['intents'][pid]={'state':'VERIFIED','scheduleDate':want['scheduleDate'],'reconciled':True};save();continue
        if current.get('status')!='scheduled' or current.get('accountIds')!=old.get('accountIds') or current.get('media')!=old.get('media'):
            raise RuntimeError('Target changed; reconcile original '+pid)
        if current.get('scheduleDate')!=old.get('scheduleDate') or current.get('summary')!=old.get('summary'):
            raise RuntimeError('Concurrent schedule/caption change '+pid)
        receipt['intents'][pid]={'state':'INTENT','before':current['scheduleDate'],'scheduleDate':want['scheduleDate']};save()
        (root/(pid+'-request.json')).write_text(json.dumps(payload,ensure_ascii=False,indent=2))
        result=planner_request(token,'PUT','/posts/'+pid,payload)
        (root/(pid+'-response.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2))
        check=extract_post(planner_request(token,'GET','/posts/'+pid))
        (root/(pid+'-readback.json')).write_text(json.dumps(check,ensure_ascii=False,indent=2))
        for key in ['accountIds','media','status','type','pinterestPostDetails','instagramPostDetails']:
            if check.get(key)!=current.get(key):raise RuntimeError('Readback changed '+key+' '+pid)
        if check.get('scheduleDate')!=want['scheduleDate'] or check.get('summary')!=want['summary']:
            raise RuntimeError('Schedule/summary readback mismatch '+pid)
        receipt['intents'][pid]['state']='VERIFIED';save()
        print('VERIFIED',want['channel'],pid,want['scheduleDate'],flush=True)
    state=load_state()
    state['notebooklmReservedSlots']=plan['notebooklmReservedSlots']
    state['policy']='owner-20261227-january-visibility'
    for rec in state.get('scheduledPosts',{}).values():
        moved=plan['posts'].get(rec.get('postId'))
        if moved:
            rec['scheduleDateUtc']=moved['scheduleDate']
            local=dt.datetime.fromisoformat(moved['scheduleDate'].replace('Z','+00:00')).astimezone(TZ_SE)
            rec['day']=local.date().isoformat();rec['scheduleDateSe']=local.isoformat()
    save_state(state)
    receipt['completedAt']=dt.datetime.now(dt.timezone.utc).isoformat();receipt['state']='VERIFIED_COMPLETE';save()
    return {'apply':True,'verified':len(receipt['intents']),'receiptDir':str(root)}

def main() -> None:
    ap = argparse.ArgumentParser(description='LevNytt continuous official NeoLife material distributor')
    ap.add_argument('--compact-january', action='store_true', help='Owner-authorized original-ID January calendar compaction')
    ap.add_argument('--start-date', type=dt.date.fromisoformat, help='First day of rolling production window, never before today')
    ap.add_argument('--source-topic', help='Read existing registry before any original topic production')
    ap.add_argument('--apply', action='store_true', help='Upload and schedule into live CB Social Planner')
    ap.add_argument('--horizon-days', type=int, default=14, help='Rolling calendar horizon in days (default 14)')
    ap.add_argument('--max-new', type=int, default=18, help='Max new scheduled posts per run (default 18)')
    ap.add_argument('--state', type=Path, default=STATE_PATH, help='State JSON path')
    args = ap.parse_args()
    if args.compact_january:
        print(json.dumps(compact_january(args.apply),ensure_ascii=False,indent=2))
        return
    if args.source_topic:
        print(json.dumps(source_preflight(args.source_topic), ensure_ascii=False, indent=2))
        return
    res = run_cycle(apply=args.apply, horizon_days=args.horizon_days, max_new=args.max_new, state_path=args.state, start_date=args.start_date)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
