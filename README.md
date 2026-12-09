# Antibiotikadosberäknare för barn

Doskalkylator för läkemedel inom tandvården, för barn och vuxna, baserad på
*Tandvårdens läkemedel* (NPO Tandvård) på 1177 för vårdpersonal. Svenska, engelska och italienska
(knapp SV | EN | IT).

`index.html` är en fristående sida (ingen build, inget konto, ingen token):

- **Kalkylator** – välj område och anledning, barn eller vuxen, läkemedel och
  formulering, ange vikt och ålder. Visar dos, doseringsanvisning för receptet,
  maxdoser, åldersgränser och varningar, och visar ett kort citat från
  1177 för vårdpersonal med den aktuella raden markerad, plus en länk som
  öppnar kapitlet och markerar raden.
- **Områden** – läkemedel på recept, akut, blödning, lokalanestesi, munvård
  (tandkräm, munskölj, gel), sedering (midazolam enligt VGR) och bettfysiologi.

## Ansvarsfriskrivning

Hobby- och utbildningsprojekt. Det är **inte en medicinteknisk produkt** och
ersätter inte klinisk bedömning. Kontrollera alltid dosen mot FASS, ePed och
regionala riktlinjer; förskrivaren ansvarar för ordinationen. Sidan körs helt
i webbläsaren och sparar eller skickar inga patientuppgifter.

## Källa och licens

- Källa: *Tandvårdens läkemedel*, 1177 för vårdpersonal (godkänt
  2025-11-07 av NPO Tandvård), med länk vid varje dos.
- Källkoden omfattas av [MIT-licensen](LICENSE).
- Citerad text från 1177 och de regionala riktlinjerna (`book/vgr*`,
  `book/dal*`) tillhör respektive upphovsrättsinnehavare och omfattas **inte**
  av licensen.

---

## English

Dose calculator for dental medicines (children and adults), based on the
Swedish guide *Tandvårdens läkemedel* on 1177 för vårdpersonal, with a short
quote and a link that opens the chapter at the right line. Runs entirely in the browser
and needs no AI service or API key.

**Disclaimer:** hobby and educational project, not a medical device and no
substitute for clinical judgement. Always check doses against official
sources; the prescriber is responsible for the prescription. No patient data
is stored or sent.

**Licence:** source code under the [MIT licence](LICENSE). Text quoted from
1177 and the regional guidelines belongs to its copyright holders and is not
covered.

## Italiano

Calcolatore di dosi per farmaci in odontoiatria (bambini e adulti), basato
sul prontuario svedese *Tandvårdens läkemedel* su 1177 för vårdpersonal,
con una breve citazione e un link che apre il capitolo alla riga giusta.

**Avvertenza:** progetto personale e didattico, non è un dispositivo medico e
non sostituisce il giudizio clinico. Verifica sempre le dosi sulle fonti
ufficiali; la responsabilità della prescrizione resta del prescrittore.
Nessun dato del paziente viene salvato o inviato.

**Licenza:** codice sorgente con [licenza MIT](LICENSE). I testi citati da
1177 e dalle linee guida regionali appartengono ai rispettivi titolari dei
diritti e non sono coperti dalla licenza.
