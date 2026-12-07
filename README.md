# Antibiotikadosberäknare för barn

Doskalkylator för läkemedel till barn inom tandvården, baserad på
*Tandvårdens läkemedel 2024–2025* (NAG Tandvårdens läkemedel).

`index.html` är en fristående sida (ingen build):

- **Kalkylator** – välj situation (antibiotikabehandling, profylax, smärta,
  lokalbedövning, sedering, anafylaxi, svamp, virus, fluorid), ange vikt och
  ålder. Visar mg per tillfälle, ml/tabletter per beredning, maxdoser,
  åldersgränser och varningar. Summering av additiv lokalbedövning.
- **AI-assistent** – svarar utifrån bokens innehåll och räknar doser med
  samma motor som kalkylatorn (verktyget `berakna_dos`).
  - Öppnad i Claude (artefakt): använder Claude direkt, ingen nyckel.
  - Öppnad t.ex. via GitHub Pages: kräver en egen Anthropic API-nyckel som
    sparas lokalt i webbläsaren och skickas direkt till api.anthropic.com.
    Använd en nyckel med kostnadstak.

Stöd för beslut – ersätter inte klinisk bedömning. Kontrollera mot FASS,
ePed och regionala riktlinjer.
