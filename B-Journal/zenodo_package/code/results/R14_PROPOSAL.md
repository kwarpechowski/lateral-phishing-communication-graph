# R14_PROPOSAL — propozycje do artykułów na podstawie wyników R14

Gałąź `r14-improvements`. Wyniki: `R14_RESULTS.md` (tam tabele i CI).

## Do artykułu A / rozprawy (kaskada)

1. **Zdanie do sekcji limitations (A/C):** strojenie hiperparametrów lekkich
   detektorów (LightGBM: num_leaves/n_estimators) daje +0.007 AUC na fuzji
   (istotne, sparowany bootstrap, 20 seedów), ale strojenie małego GNN
   walidacyjnie istotne (+0.006) na testach regresuje (−0.009) — selekcja
   konfiguracji blisko optimum jest podatna na winner's curse (odsyłacz do
   pracy D Kuraś et al.). *Koszt: 2 zdania.*
2. **Tabela/akapit o reżimowości przewagi fuzji (A/rozprawa):** fuzja (stack) dominuje
   w reżimach nominalnych i legal (AUC 0.86–0.89, wykrywalność kaskad 95–100%
   przy budżecie 1/1000), ale w stealth przegrywa z hybrydą/singlami
   (stack 0.68 vs hybrid 0.79 w legal-stealth). Wniosek: rekomendacja fuzji
   powinna być warunkowana reżimem. *Koszt: 3–4 zdania + ewentualnie 1 wiersz
   w tabeli.*
3. **Metryki incydentowe (A):** dodanie kolumny „wykryte kaskady @ budżet 1/1000"
   (stack 0.95, compa 0.87, ctx 0.63, gnn 0.21) — czytelniejsze dla czytelnika
   niż AUC. *Koszt: 1 kolumna.*

## Do dyskusji (nie wdrażać bez decyzji)

- Wariant „shipped” (eksploracyjny — wybrany po wynikach testowych; patrz sekcja
  Eksploracyjne w R14_RESULTS.md): domyślny GNN + strojone LGBM. Nie cytować jako
  wynik główny; decyzja o zmianie domyślnych hiperparametrów w kodzie bazowym
  wymaga niezależnej walidacji (np. w R15 na nowych seedach).

## Czego NIE zmieniać

- Liczb w A main/supp — wyniki R14 pochodzą z gałęzi r14-improvements i są
  ad-hoc do decyzji redakcyjnych; podstawowe tabele A pozostają na eksperymentach
  bazowych (3 tygodnie, seedy 0–19, konfiguracja domyślna).
