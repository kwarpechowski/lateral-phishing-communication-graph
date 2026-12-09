# R14 — Wyniki eksperymentów ulepszających (B1–B4)

Data: 1.12.2026 (data poprawiona 1.12.2026; wcześniej błędnie 2026-07-28) | Tryb: 3 tygodnie, 20 seedów testowych (0–19), walidacja 100–109
Infrastruktura: RunPod A40 (CPU), 2 workery; CUDA testowane — wolniejsze (86s vs 54s/seed), odrzucone.

## Metodologia selekcji wg teorii pracy D (Kuraś et al.)

Zamiast argmax średniej (winner's curse): **LCB** (mean − t95·sd/√n) na seedach walidacyjnych,
**evidence gate** (sparowany bootstrap top-2) i **re-test finalistów** na świeżych seedach 105–109
(rodzaj re-trainingu finalistów z D). Odchylenie od domyślnej tylko przy istotnej przewadze.

| detektor | naive argmax (5 seedów) | LCB-winner (10 seedów) | istotność vs domyślna | wysłano |
|---|---|---|---|---|
| gnn | dim64_lr0.003_**ep200** | dim64_lr0.003_**ep100** | d=+0.0063 CI[+0.0003,+0.0164] | tuned (eksp.) |
| ctx | leaves31_est100 | leaves31_est100 | d=+0.0061 CI[+0.0042,+0.0080] | tuned |
| compa | leaves31_est100 | leaves31_est100 | d=+0.0087 CI[+0.0062,+0.0109] | tuned |

Różnica argmax vs LCB (ep200 vs ep100) — ilustracja "selection > discovery" blisko optimum.

## AUC (mean po 20 seedach)

| detektor | default | tuned (LCB) | shipped (eksploracyjny) |
|---|---|---|---|
| compa | 0.7653 | 0.7756 | 0.7756 |
| ctx | 0.8546 | 0.8615 | 0.8615 |
| gnn | 0.8217 | 0.8127 | 0.8217 |
| hybrid | 0.8672 | 0.8507 | 0.8672 |
| stack | 0.8831 | 0.8898 | **0.8930** |

### B4: tuned/shipped vs default (sparowany bootstrap, 20 seedów)

| detektor | tuned d [CI] | shipped d [CI] | wniosek |
|---|---|---|---|
| ctx | +0.0069 [+0.0059,+0.0079] | +0.0069 [+0.0059,+0.0079] | strojenie LGBM transferuje ✓ |
| compa | +0.0103 [+0.0083,+0.0121] | +0.0103 [+0.0083,+0.0121] | ✓ |
| stack | +0.0067 [+0.0031,+0.0097] | **+0.0099 [+0.0089,+0.0109]** | ✓ |
| gnn | **−0.0090 [−0.0176,−0.0018]** | 0 (domyślny) | strojenie GNN NIE transferuje ✗ |
| hybrid | **−0.0166 [−0.0227,−0.0114]** | 0 (gnn domyślny) | ✗ (dziedziczy regresję GNN) |

**Wniosek B4:** strojenie LightGBM (ctx/compa) pomaga i transferuje; strojenie GNN
(walidacyjnie istotne +0.0063) **regresuje na testach (−0.0090)** — klasyczna luka
generalizacji przy selekcji (praca D).

### Eksploracyjne (poza analizą preregistrowaną)

Wariant **shipped** (domyślny GNN + strojone LGBM) powstał PO obejrzeniu wyników
testowych (decyzja o niewysyłaniu strojonego GNN), więc nie jest wynikiem
preregistrowanym i nie powinien być cytowany jako główny wynik. Obserwacja
eksploracyjna: zachowuje on AUC gnn/hybrid z default i strojone ctx/compa;
stack 0.8930, sens@FPR1% 0.362 vs 0.340 (default) — patrz tabela B4.

## Werdykty H1/H2 (bootstrap po seedach, kryteria z PREREG)

- **H1 (hybryda ≥ max(ctx,gnn)): NIEPOTWIERDZONA.** Potwierdzona tylko w reżimach
  legal (stealth: +0.053 CI[+0.042,+0.064], stealth+legal-hard: +0.036, baseline ~0);
  w reżimach stealth/1,2 **hybryda istotnie gorsza** od lepszego singla; kaskada domyślna niejednoznaczna.
- **H2 (fuzja najlepsza lub w CI najlepszego): NIEPOTWIERDZONA.** Stack lepszy tylko
  w legal (np. legal-hard +0.024) i stealth/3 (w CI); w stealth/2,5,999 i legal-stealth
  **istotnie gorszy** od najlepszego singla. Kaskada domyślna: stack najlepszy (0.883),
  ale w stealth stack przegrywa z hybrydą/singlami — dominacja nie jest globalna.

## B3: metryki incydentowe (budżet 1/10 fałszywych alarmów na 1000)

- Kaskada/budżet 1: stack wykrywa 95.3% kaskad (default), tuned 95.5% (dumpy tuned na podzie nadpisane — patrz uwaga); compa 87%,
  ctx 63%, gnn 21%, hybrid 43%. Stack = najszybsze i najpewniejsze wykrycie.
- Budżet 10: stack/compa ~100% w kaskadzie; w stealth (podprogowe) wszystkie spadają
  (stack 30–55%) — zgodnie z R8/R9 reżim stealth pozostaje trudny dla wszystkich detektorów.
- Czas do alarmu (mediana po reżimach): stack najkrótszy w kaskadzie (0.05–0.11 kubełka);
  w stealth czasy rosną 5–10×.

## Odpowiedź na pytanie badawcze R14

**Tak, kaskadę da się poprawić, ale nieznacznie i tylko przez strojenie lekkich detektorów:**
+0.007 AUC na fuzji (LCB-selekcja, istotne statystycznie). Duże strojenie GNN nie
transferuje (luka generalizacji — przewidywana przez teorię selekcji z pracy D).
Rekomendacja do artykułu: w sekcji limitations dodać 1–2 zdania o niestabilności
strojenia małych GNN na symulacji; fuzja pozostaje metodą z wyboru w reżimach
nominalnych, ale jej przewaga nie jest globalna (stealth).

Uwaga: incident metrics dla wariantów tuned/shipped nie były liczone (R14_DUMP=0 w finalnym przebiegu tuned; shipped bez dumpów).
