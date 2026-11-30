# Checklista repo przed wysyłką (data: 2026-11-28)

**Stan sprawdzony:** `github.com/zxhouse/iterate-test-ml` → **REPO PUSTE** ("This repository is empty").

Manuskrypt (Data availability) obiecuje w repo:

| # | Obietnica z manuskryptu | Check |
|---|---|---|
| 1 | Trzy wyliczone landskapy MLP (73 728 runów, per-seed validation + test accuracy) | ☐ |
| 2 | Kompaktowe tabele NAS-Bench-201 i HPOBench wydedukowane do badań | ☐ |
| 3 | Testbed (landscape builders, strategie wyszukiwania, evidence gate, runner eksperymentów) | ☐ |
| 4 | Surowe wyniki (raw results) wszystkich eksperymentów | ☐ |
| 5 | Skrypty reprodukujące **każdą** figurę i **każdą** tabelę | ☐ |
| 6 | Licencja MIT | ☐ |
| 7 | README: jak odtworzyć wszystko jednym poleceniem | ☐ |

**Zalecenia:**
- Push całości **przed wysyłką** — recenzent Elseviera kliknie link z Data availability; puste repo w momencie recenzji odrzuca deklarację reprodukowalności w 10 sekund.
- Tag `v1.0-submission` + release → Zenodo → DOI do cytowania w Data availability (Elsevier lubi stabilne DOI zamiast live-linku).
- Sekcje 4.6.1 obiecują: *"All earlier results are kept in the repository"* — pamiętać o katalogu z wynikami sprzed naprawy buga bramki i sprzed zmiany protokołu (audit trail dla recenzenta).
- Wersjonowanie danych dużych: jeśli 73k runów > limit GitHub (100 MB/file), użyć Git LFS albo release-assetów.

---

# Handoff: analiza ρ ex ante (odpowiedź na G1 recenzji)

Recenzja (`recenzja.pdf`, G1) prosi o protokół i pomiar estymacji ρ **przed** wyszukiwaniem.
Dane (24 seedy) są po stronie Pawła — gotowy skrypt: **`rho_early_estimate.py`** (obok).

Uruchomienie na danych landskapu:
```
python rho_early_estimate.py --csv <landscape_runs.csv>        # kolumny: config_id,seed,val_acc
python rho_early_estimate.py --csv ... --out rho_table.csv     # + zapis tabeli
```
Skrypt: (1) liczy prawdziwe ρ (top 5% wg pełnej prawdy), (2) symuluje pilot ex ante
(J konfiguracji × m powtórzeń, wg protokołu z G1), (3) raportuje ρ̂/ρ i odchyłkę
dla siatki budżetów pilota. Tryb `--demo` do testu bez danych.

**Zdanie do §3.3 (placeholder do uzupełnienia liczbami ze skryptu):**
> In a pilot with J=20 random configurations trained m=3 times each (60 runs, 6% of
> the search budget), the estimate of rho differed from its full-data value by a
> median of XX% across the three landscapes, enough to select the same re-testing
> share in XX/36 of the landscape-by-noise cells of Figure 4.

**Ważna własność (wbudowana w skrypt, widoczna w --demo):** pilot losowych konfiguracji
widzi top-slice szerszy niż prawdziwe top 5% przy optimum → **s jest zawyżone → ρ̂
zaniżone**. Bias działa więc w kierunku konserwatywnym: jeśli nawet ρ̂ z pilota jest
duże, prawdziwe ρ jest większe i re-testing tym bardziej konieczny. To zdanie
uzasadnienia warto wpleść w §3.3 — czyni z niedoskonałości estymatu feature, nie bug.

Wstawić J/m dające <15% odchyłki na Digits/Letter/Fashion; jeśli więcej niż jedna
para (J,m) spełnia, wybrać najtańszą.
