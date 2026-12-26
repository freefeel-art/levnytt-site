# NeoLife Sverige – Godkännandeunderlag för konsumentkalkylator och VFM-videor (LevNytt.se)

**Status:** Förberedd på lokal staging-gren `feature/membership-calculator-approval` (**ej publicerad live på `levnytt.se`** förrän godkännande från NeoLife Sverige eller uttryckligt publiceringsbeslut från ägaren).  
**Datum:** 2026-12-26  
**Ansvarig återförsäljare:** Jarmo Halonen, Oberoende NeoLife-återförsäljare (Sponsor-ID `41-830928`)  
**Webbplats:** `https://levnytt.se/`  
**Mottagare vid godkännandebegäran:** `kundservice@se.neolife.com` (NeoLife International AB, Hulda Mellgrens Gata 3, 421 32 Västra Frölunda)

---

## 1. Bakgrund och regelkontroll

Enligt *Regler för en NeoLife återförsäljare* (`Kodnr. 1263/SE 06-2023`):
- **Sektion B, b) (s. 10):** *"Webbsidor, domännamn, sociala medier och allt annat material med anknytning till NeoLife måste också godkännas av ditt NeoLife-kontor."*
- **Sektion B §21 (s. 12):** *"Endast rekommenderat kundpris får presenteras utan lösenord."*
- **Sektion B §17, §19–§20, §25–§26 (s. 12):** Aktuella filmer producerade av NeoLife får visas oredigerade; Smart Kits får marknadsföras som en rimlig företagsstart; all information ska vara sanningsenlig och inte vilseledande.

**Resultat av kontroll av befintligt godkännande:** Inget skriftligt förhandsgodkännande från NeoLife International AB finns dokumenterat för `levnytt.se` eller för lönsamhetskalkylatorn. Därför har ändringarna förberetts och verifierats på en separat lokal staging-gren (`feature/membership-calculator-approval`) utan att ändra produktionsgrenen `main`.

---

## 2. Vad som ingår i godkännandepaketet

### A. Konsumentinriktad kalkylator på `/finns-det-billigare-alternativ` och guide på `/lonar-sig-525-kr-registrering-neolife`
- **Inga återförsäljarpriser (ÅF-pris) publiceras** — varken synligt i HTML eller dolt i JavaScript/JSON (`content/products/prices.json`, `content/products/product-data.js`, `assets/js/savings-calculator.js`).
- **Ingen fast rabattprocent tillskrivs NeoLife:** Användaren anger själv sin månatliga konsumtion i rekommenderat kundpris och justerar ett eget räkneexempel mellan **15 % och 25 %** med tydlig text om att NeoLife inte anger någon fast publik rabattprocent och att exakta återförsäljarpriser visas först efter inloggning.
- **Offentliga och verifierade villkor (SE 09.2026):**
  - Registrering: Basic Business Kit **525 kr** inkl. moms år 1, förnyelse **500 kr/år**.
  - Frakt (DHL Servicepoint): Vanlig kund **60 kr**; återförsäljare **125 kr inkl. moms** (under 250 PV) respektive **0 kr** (order från 250 PV). *Stående order* ingår **inte** i kalkylatorn eftersom det främst hör till återförsäljarverksamheten/kompensationsplanen.
  - Returrätt: Tydlig åtskillnad mellan vanlig kund (**14 d ångerrätt + 100 % nöjd-kund-returrätt**, Sektion A §6 a) och återförsäljare (**30 d ångerrätt + 12 mån 90 % återköpsgaranti på oöppnade varor**, Regler för återköp §1–§3).
  - Ärlig slutsats: Kalkylatorn talar uttryckligen om när det är **billigare att förbli vanlig kund**.

### B. Officiella Value For Money -videor (oredigerade med prishänvisning utanför videon)
- `https://www.neolifemedia.com/ne/market/se/video/product/vfm-homecare-se-subs.mp4` (`/finns-det-billigare-alternativ`)
- `https://www.neolifemedia.com/ne/market/se/video/product/vfm-nutrition-se-subs.mp4` (`/finns-det-billigare-alternativ` och `/neolife-pro-vitality`)
- Båda videorna visas helt **oredigerade** direkt från `neolifemedia.com` med följande synliga text direkt utanför videospelaren:
  > *"Priserna i videon gäller vid inspelningstillfället. För aktuella priser, se NeoLifes gällande prislista."* (med länk till `cust_pricelist-se.pdf`).

---

## 3. Färdigt svenskt e-postutkast till `kundservice@se.neolife.com` (SKICKAS EJ AUTOMATISKT)

> **Ämne:** Begäran om granskning och godkännande av webbsida och konsumentkalkylator – LevNytt.se (ID 41-830928)
>
> Hej NeoLife Kundservice,
>
> Jag heter Jarmo Halonen och är oberoende NeoLife-återförsäljare (Sponsor-ID 41-830928). Jag driver den oberoende konsumentinformationswebbplatsen **LevNytt.se**, där det tydligt framgår i sidhuvud och sidfot att webbplatsen drivs av en oberoende NeoLife-återförsäljare.
>
> I enlighet med NeoLifes svenska Regelbok (Sektion B, punkt b samt §19–§21 och §25–§26) önskar jag er granskning och godkännande av två uppdateringar innan publicering:
>
> 1. **Konsumentkalkylator för egen lönsamhetsbedömning** (på `/finns-det-billigare-alternativ` samt kompletterande guide på `/lonar-sig-525-kr-registrering-neolife`):
>    - Inga återförsäljarpriser (ÅF-priser) publiceras eller lagras i koden – endast rekommenderat kundpris, offentlig registreringsavgift (Basic Business Kit 525 kr år 1 / förnyelse 500 kr) och gällande fraktvillkor (60 kr för kund; 125 kr för enstaka återförsäljarorder under 250 PV; 0 kr från 250 PV).
>    - Besökaren väljer själv sin uppskattade månadsförbrukning och en egen antagen exempelprocent (15–25 %) med tydlig upplysning om att NeoLife inte anger en fast publik rabattprocent och att exakta återförsäljarpriser visas först efter inloggning.
>    - Kalkylatorn redovisar skillnaden i returrätt (100 % nöjd-kund-returrätt endast för kunder respektive 30 dagars ångerrätt / 12 månaders 90 % återköpsgaranti för återförsäljare) och visar ärligt när det är mer fördelaktigt att handla som vanlig kund.
>
> 2. **Officiella Value For Money-videor (Home Care och Nutrition):**
>    - Vi önskar bekräftelse på att vi får fortsätta visa NeoLifes officiella svensktextade filmer `vfm-homecare-se-subs.mp4` och `vfm-nutrition-se-subs.mp4` helt oredigerade direkt från `neolifemedia.com`, med följande förtydligande text utanför videospelaren: *"Priserna i videon gäller vid inspelningstillfället. För aktuella priser, se NeoLifes gällande prislista."*
>
> Jag skickar gärna skärmdumpar eller förhandsvisning av sidorna om ni vill granska dem i detalj.
>
> Vänliga hälsningar,  
> **Jarmo Halonen**  
> Oberoende NeoLife-återförsäljare (ID 41-830928)  
> LevNytt.se / Profit & Privilege  
> info@profitandprivilege.com
