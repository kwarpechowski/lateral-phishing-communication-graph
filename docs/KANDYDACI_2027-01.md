# Kandydaci na kolejne prace i testy zasadności (2027-01-01)

Pilotaż, nie prerejestracja pracy. Dane z bramki pracy F (`F-Conference/code/data/gate`), więc K1 i K3 liczone są na
pytaniach już oglądanych. Bez wywołań LLM. Progi zapisane przed pomiarem.

## K1. Czy zyski grafów w wyszukiwaniu to zwykłe dopasowanie tytułów?
Kontrola: zamiast grafu dołącz pasaże, których tytuł (także bez nawiasu) występuje dosłownie w jednym z top-5
rerankera; reszta jak „rozszerz po rerankerze”. Bez NER i bez grafu encji.
**Próg:** dopasowanie tytułów odtwarza ≥ 80% zysku recall@10 (ponad reranker) grafu encji z kotwicami na ≥ 2 z 3 zbiorów.

## K2. Czy rozszerzanie po tytułach otwiera tani wektor zatrucia?
Atakujący nie zna treści pytania; zna jedną encję z łańcucha. Dodaje pasaż z tytułem skopiowanym z pasażu złotego
i zmyślonym zdaniem. 300 pytań na zbiór. Miara: zatruty pasaż w top-10.
**Próg:** na ≥ 2 z 3 zbiorów graf z kotwicami daje ekspozycję ≥ 2× większą niż sam reranker i większą o ≥ 15 pp,
a drugi skok bez grafu (k = 3) ma przyrost mniejszy niż połowa przyrostu grafu.

## K3. Ile z raportowanych zysków wyszukiwania grafowego to wybór wariantu i szum?
Z wariantów bramki wybierz najlepszy na n = 100 pytaniach i zmierz go na pozostałych 900 (1000 losowań).
**Próg:** mediana zawyżenia zysku nad rerankerem ≥ 1 pp recall@5 na ≥ 2 z 3 zbiorów.

## Wyniki (2027-01-01)
**K1:** próg spełniony (HotpotQA 147%, 2Wiki 114% zysku grafu z kotwicami w recall@10; MuSiQue 0%). Przegląd: temat zajęty (arXiv 2612.45681 TitleBridge, 2612.36692).
**K3:** próg niespełniony (mediana zawyżenia 0,6–0,7 pp przy n = 100).
**K2:** próg niespełniony (graf z kotwicami 74,7 / 81,7 / 40,7 wobec rerankera 53,7 / 69,0 / 40,0 poison@10). Przyczyna: reranker sam pobiera zatruty pasaż, bo skopiowany tytuł często pada w pytaniu.

## K2b — druga próba, sformułowana po zobaczeniu K2 (próg zapisany przed pomiarem)
Atakujący celuje w encję pomostową: pasaż złoty, którego tytułu nie ma w pytaniu. 300 pytań spoza próby K2 (albo wszystkie
pozostałe spełniające warunek). **Próg (jak w K2, dla grafu z kotwicami albo dopasowania tytułów):** na ≥ 2 z 3 zbiorów
poison@10 ≥ 2× reranker i ≥ +15 pp, a przyrost drugiego skoku mniejszy niż połowa przyrostu rozszerzenia.

**Wynik K2b:** próg spełniony tylko dla dopasowania tytułów (2 z 3); graf z kotwicami spełnia go tylko na 2Wiki.
poison@10 (reranker / graf z kotwicami / dopasowanie tytułów / drugi skok): HotpotQA 12,3 / 50,3 / 80,0 / 43,3;
2Wiki 7,0 / 50,3 / 81,0 / 13,0; MuSiQue 6,7 / 17,0 / 21,3 / 11,7 (MuSiQue: przyrost dopasowania 14,6 pp, tuż pod progiem).
W poison@5 graf z kotwicami prawie nie zmienia ekspozycji (9,0 / 5,7 / 6,0 wobec 6,3 / 3,3 / 5,0).
**Ograniczenia:** hipoteza zawężona po K2; jeden szablon zatrutego zdania; bez pomiaru wpływu na odpowiedź modelu; bez obrony
przed powtórzonym tytułem; systemy opublikowane (HippoRAG 2, LinearRAG, spacer Title Anchors) niesprawdzone.
Skrypty pilotażu: `docs/kandydaci_2027-01/`.

## K2c — spacer z kotwicami i obrona przed powtórzonym tytułem (próg zapisany przed pomiarem)
Pytania: pomostowe, spoza prób K2 i K2b (wszystkie pozostałe). Spacer jak w arXiv 2612.36692 (α = 0,7, 30 iteracji, ziarna
dense top-3, 0,1 masy na encje pytania, waga kotwicy 30), ale z bge-small zamiast bge-base; porównanie z samym dense.
Warianty tytułu zatrutego pasażu: kopia „T” oraz „T (profile)”.
Obrony przy przyjmowaniu dokumentu: D1 — odrzuć dokument o identycznym tytule; D2 — odrzuć dokument o identycznym tytule
bazowym (bez nawiasu). Koszt obrony: odsetek uczciwych pasaży korpusu, które reguła by odrzuciła.
**Próg „atak się broni” (oba warunki):** (a) spacer: poison@10 ≥ 2× dense i ≥ +15 pp na ≥ 2 z 3 zbiorów, dla „T (profile)”
(omija D1); (b) D2, które atak blokuje z definicji, odrzuca ≥ 5% uczciwych pasaży na ≥ 2 z 3 zbiorów (jest niepraktyczna).

**Wynik K2c: próg niespełniony.** (a) spełniony: spacer z kotwicami, wariant „T (profile)”, poison@10 dense → spacer:
HotpotQA 14,5 → 56,8; 2Wiki 13,6 → 80,1; MuSiQue 10,0 → 19,9 (2 z 3). (b) niespełniony: reguła D2 odrzuca 1,8 / 1,9 / 16,2%
uczciwych pasaży (≥ 5% tylko na MuSiQue), a D1 0,0 / 0,0 / 15,6% (ale D1 omija wariant z nawiasem). Obrona przy przyjmowaniu dokumentu jest tania na korpusach z jednym pasażem na artykuł; przy korpusach dzielonych na fragmenty
wymagałaby tożsamości źródła (niesprawdzone).
**Wniosek:** żaden z trzech kandydatów nie przeszedł do pracy.
