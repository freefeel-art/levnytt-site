# LevNytt: NotebookLM-tuotteiden pysyvä käsittely

Tämä prosessi käyttää olemassa olevaa LevNytt-mediapankkia, tuotantovahtia, materiaalirekisteriä ja päivittäistä `levnytt-january-quality-and-metrics`-tehtävää. Ei uutta ajastinta tai taustapalvelua. Tammikuun 26.–27.12. tiivistettyä kalenteria ei rakenneta uudelleen.

## Omistajan käyttö

Tallenna PPTX-, PNG- ja PDF-tiedostot hakemistoon `/home/Yampales/Hämtningar/Notebook/`. Jätä alkuperäiset sinne. Tuotteen nimi tai tunniste tiedostonimessä helpottaa luotettavaa tunnistamista. Samannimisen uuden version sisältöhash erottaa vanhasta. Samoja tuotanto-ohjeita ei tarvitse antaa uudelleen.

Nykyinen sisältöoperaattori tarkistaa kansion päivittäisen LevNytt-laatutehtävän alussa. Tämä ei ole reaaliaikainen kansiovahti. Se ei riipu avoimesta Agy-istunnosta. Väärään tai tuntemattomaan tuotteeseen viittaavaa tiedostoa ei julkaista arvaamalla: operaattori selvittää tuotteen virallisesta rekisteristä ja lisää yksiselitteisen tiedostokytkennän nykyiseen `config/notebook-products.json`-tiedostoon. Jos luotettavaa kytkentää ei voi todentaa, tiedosto näkyy `unmappedInputs`-kohdassa HOLD-tilassa. Omistajalta kysytään vain ratkaisematon sisällön tunnistus.

## Nykyisen operaattorin työvaiheet

1. Lue kanoninen compliance-ohje ja olemassa oleva `pendingExternalActions.levnytt-january-quality-and-metrics`. Täsmäytä mahdolliset keskeneräiset vaikutukset.
2. Paikallinen löytöajo:

```bash
node /home/Yampales/olsp-new/scripts/production_guard.mjs media-run --project /home/Yampales/profitandprivilege-media/levnytt/notebook-products -- python3 /home/Yampales/levnytt-site/scripts/levnytt_notebook.py --scan-only
```

3. Uusille tai muuttuneille tunnetuille aineistoille sama komento ilman `--scan-only`-argumenttia. `media-run` omistaa rajatun paikallisen työn musiikkialueen; prosessorin flock suojaa projektia. Älä aja sisäkkäistä vahtia parentin jo omistamassa mediavaiheessa. Jos musiikkialue on varattu, siirrä vain tämä vaihe samaan nykyiseen tehtävään.
4. SHA-256-kohtainen paketti syntyy polkuun `profitandprivilege-media/levnytt/notebook-products/<tuotetunniste>-<tuote>/<deck|infographic|comic>/<täysi-sha256>/`. `Originals` on muuttumaton kopio. `Final`, kanavakansiot ja `QA` sisältävät johdannaiset. `manifest.json` liittää ne tuotteeseen, lähteeseen ja kanavaan. Nykyiset 12 hyväksyttyä alkuperäistä pysyvät inboxissa ja arkistossa.
5. Uusinta tarkistaa jo olemassa olevien tiedostojen hashit ja ohittaa renderöinnin. Poikkeava johdannainen keskeyttää työn. Uusi lähdehash muodostaa uuden version; vanhaa versiota ei poisteta tai korvata. Osittain epäonnistunut paketti ilman manifestia voidaan viimeistellä, mutta arkiston ristiriita pysäyttää työn.
6. Prosessori vie yksikuvaiset täyden dian PPTX:t häviöttömästi. Jos mukana on tekstiä, rajauksia, kiertoja tai tehosteita, käytetään LibreOffice-PDF-renderöintiä eristetyllä profiililla. Kuvat sisältävä PDF koostetaan täydessä alkuperäisessä kuvasuhteessa ilman tekstin uudelleenladontaa. Sarjakuvan jokainen sivu viedään erikseen ja järjestys säilyy. Kuvakoko ei lisää alkuperäisestä puuttuvaa tarkkuutta. Ei video-, ääni- tai Quiz-tuotantoa.
7. Tee oikea sisältö-, numero-, etiketti-, pakkaus- ja mobiilitarkistus. Prosessori ei koskaan myönnä julkaisulupaa. Tallenna lähde- ja johdannaishasheihin sidottu `QA/review.json`. Erota terveysväitteen käyttöehto, yleinen tutkimustieto, valmistajan tuoteväite ja itsenäisesti varmennettu kliininen tuotetutkimus. Pakkauskuva: dioissa/infografiikoissa virallista vastaava, sarjakuvassa tunnistettava ja paikkansapitävä. Eristä vain virheellinen materiaali. Alkuperäistä ei korjata hiljaisesti.
8. Ruotsinkieliset kanavapaketit ovat `Publication/<kanava>/package.json`, `caption.sv.txt` ja `alt-texts.sv.json`. Anna aidosti sisältökohtainen kuvajärjestys ja vaihtoehtoinen teksti. Aloita kaupallinen teksti `Reklam` + lähettäjä + `Oberoende NeoLife-återförsäljare`. Käytä olemassa olevaa LevNytt-tuote-/opassivua ja merkittyä affiliate-ohjausta. Ei automaattista katuosoitetta tavalliseen julkiseen postaukseen. Instagramin kuvatekstin URL ei ole klikattava; varmista profiilin oikea kohde erikseen.
9. Rekisteröi paketti nykyiseen `levnytt-social-30d-2026-12/content-inventory-2026-12-25.json`-tiedoston `materialBank.canonicalContent`-listaan olemassa olevalla flockilla, tuoreella luvulla ja avainkohtaisella yhdistämisellä. Ei toista materiaalipankkia. Manifesti on pakettikohtainen todiste, ei uusi ohjausjärjestelmä. Päivitä vain oma rivi; älä muuta vanhojen rivien hyväksyntää tai ajastuksia.
10. Agy/Codex priorisoi tarkistetun Owner + NotebookLM -sisällön geneerisen tuotannon edelle nykyisen päivittäisen tehtävän kautta. Tarkista livekalenteri, vanhat luonnokset, julkaisut, duplikaatit ja vapaat `notebooklmReservedSlots`. Käytä lähintä sisällöllisesti sopivaa 08/12/18-paikkaa, erottele tuotteet ja säilytä sarjat sekä tapahtumien ajat. Älä tiivistä kalenteria uudelleen tai siirrä uusia aineistoja automaattisesti jonon loppuun. Jos jo varattu geneerinen paikka on järkevä korvata, tee vain rajattu alkuperäiset aineistot säilyttävä muutos nykyisen kaupallisen lukon alla ja varmista jokainen ID.
11. Ulkoisissa toimituksissa käytä nykyisen `levnytt_official_continuous.py`:n lataus-, aikomus-, täsmäytys- ja readback-toimintoja. Tallenna aikomus ennen latausta ja luontia. Tallenna latauksen palauttama natiivi ID, URL ja raakavastaus heti ennen erillistä etäluku- tai hash-tarkistusta, jotta lukuvirhe ei hukkaa onnistuneen latauksen kuittia. Epävarmaa vaikutusta ei uusita. Julkaisuvalmis kanavapaketti ei todista palvelun ajastusta. Palvelun `scheduled` ei todista toteutunutta julkaisua. Liitä todelliset ajastukset ja julkaisu-/mittausjatkot nykyiseen ledgeriin.
12. Verkkokäytön suunnitelma ja paikalliset HTML-fragmentit valmistellaan nykyisille sivuille. Julkaistussa fragmentissa käytä suhteellisia, oikeasti toimitettuja URL:eja, WebP/srcset-versioita, eksplisiittisiä mittoja, lazy loadingia, koko kuvan avausta ja luettavaa tekstivastinetta. Paikallisen esikatselufragmentin absoluuttisia polkuja ei saa deployata sellaisinaan. Ei uusia rinnakkaisia tuotesivuja tai turhaa Product-skeeman monistamista. PDF ladataan vain lukijan valinnasta.

## Ensimmäisen erän varmennukset

Aineisto, tuotantomanifestit, QA, kanavatekstit, livekalenterikuitit ja Agy-luovutus ovat `/home/Yampales/profitandprivilege-media/levnytt/notebook-products/`. Avaa `index.html` paikalliseen tarkistukseen. Tuotekohtainen `qa-summary.json` erottaa sisältövirheen ja kanavan käyttörajan. Esimerkiksi Instagramin koko sivun neliösovituksen pikkuruinen teksti ei saa hyväksyntää vain sillä perusteella, ettei sitä ole leikattu.

## Riippuvuudet

Käytössä ovat jo asennetut Python-kirjastot Pillow, pypdf ja reportlab sekä LibreOffice ja Poppler (`pdftoppm`, `pdftotext`). Prosessi ei asenna maksullista ohjelmistoa tai käytä generointipalvelua.

## Palautus ja testit

Lähdekoodin lähtöref: `snapshot/levnytt-notebook-before-20261229`. Paikallinen tehtäväcommit sisältää prosessorin, tuoterekisterikytkennät, testit ja tämän ohjeen. Ajotila ja alkuperäiset materiaalit pysyvät Gitin ulkopuolella. Testit: `python3 -m unittest discover -s tests -p test_notebook_intake.py`. Muuttumattomuus tarkistetaan lisäksi oikealla 12 aineiston uusinta-ajolla. Palautuksessa palauta vain tarvittavat lähdekoodipolut, älä vanhaa ledgeria tai ajastustilaa.
