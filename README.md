# Předjíždění ve Formuli 1 - detekce z polohových dat a model

Kód k bakalářské práci *Formule 1: Analýza předjetí z polohových dat a model pravděpodobnosti úspěšného předjetí* (FIS VŠE).

Z polohových dat OpenF1 najde předjetí na trati, sestaví tabulku příležitostí k předjetí a odhadne logistickou regresi. Zatím na jednom závodě: VC Itálie 2024 (Monza).

## Struktura

| Soubor | Co dělá |
| --- | --- |
| `data.py` | stáhne surová data závodu z OpenF1 do `raw/<rok>-<okruh>/` |
| `overtake.py` | detekce předjetí a tabulka příležitostí |
| `monza_track.py` | mapa okruhu s předjetími (volá se z `overtake.py --track`) |
| `main.py` | logit model nad tabulkou příležitostí |
| `raw/2024-monza/` | surová data Monzy 2024 (poloha, kola, boxy, pneumatiky, zprávy ředitele závodu) |
| `overtakes_clean.csv` | výstup: čistá předjetí na trati |
| `opportunities.csv` | výstup: příležitosti k předjetí s výsledkem a proměnnými |

## Instalace

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`source venv/bin/activate` je potřeba spustit v každém novém terminálu.

## Spuštění

```bash
python3 overtake.py               # detekce předjetí a příležitostí
python3 overtake.py --track       # totéž + mapa okruhu
python3 main.py                   # model
```

Data Monzy 2024 jsou v repozitáři, stahovat je není potřeba. Pro jiný závod uprav seznam `ZAVODY` v `data.py` a spusť:

```bash
python3 data.py
```

Stažení polohy vozů trvá několik minut. Pokud OpenF1 vrátí chybu 401 (omezení během živých relací), lze se přihlásit:

```bash
export OPENF1_USER="email"
export OPENF1_PASS="heslo"
```

## Postup ve zkratce

1. Z polohy vozů se spočítá ujetá vzdálenost od startu D. Kdo má větší D, je na trati vepředu.
2. D všech vozů se přepočítá na společnou časovou osu po 0,5 s.
3. Změna pořadí dvou vozů podle D = kandidát na předjetí.
4. Filtry: kmitání (pořadí musí vydržet 3 s a náskok aspoň 5 m), 1. kolo, zastávky v boxech, zastavený vůz.
5. Příležitost = dvojice vozů v jednom kole, kdy byl útočník aspoň chvíli do 1 s za soupeřem a na začátku kola byl za ním.
6. Logit: `overtake ~ gap_start + tyre_age_diff + compound_diff + lap`, směrodatné chyby clusterované po dvojicích.

## Poznámky k datům

- Souřadnice `x`, `y` v `location.csv` jsou v decimetrech.
- Bod (0, 0) znamená neznámou polohu (vůz v garáži).
- `date` v `pit.csv` je čas výjezdu z boxové uličky, ne vjezdu.

## Výsledky (Monza 2024)

- 81 čistých předjetí, 316 příležitostí.
- Mezera na začátku kola a rozdíl stáří pneumatik mají prokazatelný vliv na šanci předjet. Směs pneumatik a fáze závodu ne.
- AUC na kolech, která model neviděl: 0,92.

Výsledky jsou z jednoho závodu a jsou orientační.

Data: [OpenF1](https://openf1.org) (neoficiální přístup k datům časomíry F1).
