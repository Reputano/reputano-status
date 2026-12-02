# reputano-status

Statussidan för reputano.se. Byggd på samma idé som alkama-status.

- **Vad den visar:** webbplatsen, appen, databasen och de schemalagda jobben (via `/health`), om SMS-nödstoppet är på, och säkerhetscertifikatet. Inga uppgifter om kliniker, patienter eller meddelanden.
- **Data:** `data/status.json`, skrivs av `scripts/check.py` som körs av `.github/workflows/check.yml` var sjätte timme på GitHubs egna runners (repot är publikt, så minuterna är gratis).
- **Planerat underhåll:** `data/maintenance.json`, redigeras med en commit. Tider i UTC.
- **Hosting:** GitHub Pages, medvetet utanför DigitalOcean, så att sidan fungerar när produktionen inte gör det.

## Regeln

Sidan visar aldrig grönt utan en mätning bakom sig. Saknas data, eller är den äldre än två kontrollintervall, står det **Inaktuell data**.

## Köra lokalt

```bash
python3 scripts/check.py        # skriver data/status.json
python3 -m http.server 8000     # öppna http://localhost:8000
```
