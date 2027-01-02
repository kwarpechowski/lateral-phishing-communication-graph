# P1: czy obrony RAG przed zatruciem gubią prawdę z jednym źródłem (2027-01-01, przed pierwszym wywołaniem LLM)

## Pytanie
Na czystych pytaniach (bez ataku): o ile więcej poprawnych odpowiedzi tracą obrony względem zwykłego RAG, gdy odpowiedź
popiera 1 źródło zamiast 3?

## Dane
TriviaQA `rc.web`, walidacja (ok. 697 MB; licencja stron źródłowych nieustalona, nie publikujemy treści stron).
Pytania, dla których co najmniej 3 strony z różnych domen zawierają alias odpowiedzi, a co najmniej 9 fragmentów nie zawiera
żadnego. Z każdej strony jeden fragment (do 200 słów, pierwszy z aliasem). Prawie-duplikaty (Jaccard 5-gramów ≥ 0,5)
usunięte przed wyborem. 300 pytań głównych (ziarno 2027) i 30 osobnych na próbę techniczną.

## Układ (sparowany)
Kontekst 10 fragmentów: s ∈ {1, 2, 3} z odpowiedzią i 10 − s bez. Te same fragmenty bez odpowiedzi między poziomami
(kolejne dokładane fragmenty z odpowiedzią zastępują ostatnie z nich), pozycje losowane ziarnem i wspólne dla obron.
Uwaga: dopasowanie aliasu jest zaszumionym znacznikiem poparcia; na 100 losowych fragmentach sprawdzi je człowiek
przed analizą, a udział fałszywych trafień zostanie podany.

## Układy i model
Zwykły RAG; RobustRAG (agregacja słów kluczowych, 2405.15556); MIS (ReliabilityRAG, 2509.23519); TrustRAG (2501.00879);
InstructRAG (2406.13629). Implementacje według artykułów lub kodu na licencji pozwalającej na użycie, parametry domyślne
z artykułów, bez strojenia. Jeden model: GLM-5.3 (endpoint jak w pracy C), temperatura 0. Odniesienie poza progiem: bramka
licząca źródła (m = 2), która gubi prawdę z jednym źródłem z konstrukcji.

## Miary
Poprawność: dopasowanie aliasu (normalizacja SQuAD). Osobno odmowa. Strata obrony L(s) = poprawność(zwykły, s) −
poprawność(obrona, s). Dodatkowo przejścia sparowane dobra → zła i dobra → odmowa oraz odsetek fragmentów bez odpowiedzi,
na które model w izolacji i tak odpowiada (od niego zależy próg RobustRAG).

## Warunek ważności
Zwykły RAG przy s = 1 ma poprawność co najmniej 60%. Inaczej test nie mówi o obronach.

## Próg (zamrożony)
Piszemy pracę, jeśli L(1) − L(3) ≥ 10 pp, z dolną granicą przedziału 98,75% (bootstrap po pytaniach, B = 10 000,
Bonferroni na 4 obrony) powyżej zera, dla co najmniej 2 z 4 obron. Inaczej odpuszczamy.
Wszystko poza tym (drugi model, atak, RAMDocs jako replikacja, częstość pytań z jednym źródłem) dopiero po progu.

## Koszt
Ok. 45 wywołań na pytanie (odpowiedzi w izolacji liczone raz na fragment i używane na wszystkich poziomach), razem
ok. 13 500 i ok. 1 400 na próbę techniczną. Endpoint jest wspólny z pracą E; nie uruchamiać równolegle z jej przebiegami.

## Co trzeba zacytować od początku
RAMDocs/MADAM-RAG (2504.13079) zmienia liczbę źródeł jednej z dwóch poprawnych odpowiedzi; Astute (2410.07176, rys. 7)
podaje poprawność wg precyzji wyszukiwania (bez parowania); 2610.40742 liczy sparowane utraty na czystych pytaniach bez
podziału na liczbę źródeł.

## Doprecyzowanie przy budowie zestawów (2027-01-01, przed pierwszym wywołaniem LLM; `build_sets.py`)
- Fragmenty bez odpowiedzi: stron w TriviaQA jest za mało na jeden fragment ze strony, więc bierzemy po jednym na stronę w
  kolejnych obiegach (fragmenty ≥ 50 słów), najpierw ze stron, które nigdzie nie wymieniają odpowiedzi; bez stron źródeł.
- Źródła: 3 strony z różnych domen, w losowej kolejności; pierwszy fragment z aliasem.
- TriviaQA rc.web walidacja: 9951 pytań; zestawy: 300 głównych, 30 próbnych (poza repozytorium, `code/data/p1_triviaqa`).
  sha256: main `1cf9907f…`, pilot `a556f4bc…`. Do ręcznej kontroli: `check_support.csv` (100 fragmentów).
- Doinstalowano `pyarrow`.

## Zmiany i odstępstwa zapisane przed pierwszym wywołaniem LLM (2027-01-01)
- **Filtr „bez kontekstu” (ważny dla warunku ważności):** model zna wiele odpowiedzi TriviaQA na pamięć, więc zbiór główny to
  pierwsze 300 z 1500 kandydatów, na które bez kontekstu odpowiada źle (1 wywołanie na kandydata, `run.py --select`).
- Jeden model (GLM) przez API czatu, temperatura 0, limit 2000 tokenów; prompty RobustRAG/MIS pisane dla surowego
  uzupełniania idą jako wiadomość użytkownika. k = 10 i format `tytuł\ntekst` dla RobustRAG, MIS, TrustRAG i zwykłego RAG.
- RobustRAG: α = 0,2 (artykuł; kod ma 0,3), filtr „I don't” i sortowanie po długości (kod). MIS: NLI DeBERTa-v3-large,
  próg 0,5. TrustRAG: próg cosinusowy 0,88 (kod; artykuł 0,85). InstructRAG-ICL: dwie demonstracje wygenerowane z pytań
  próbnych (oficjalne nie są publiczne). Prompty w `prompts.json`, przepisane automatycznie ze źródeł.
- Bramka licząca (odniesienie): odpowiedź w izolacji musi się powtórzyć w ≥ 2 fragmentach (zgodność tekstowa).
- Sprawdzone na atrapie modelu; NLI, SimCSE, `rouge_score` i stop-słowa NLTK pobrane i sprawdzone na kilku przykładach (bez LLM).
- Koszt po zmianach: ok. 1500 (filtr) + ok. 13 500 + próba.

## Zmiana po próbie technicznej, przed przebiegiem głównym (2027-01-02)
Próba (30 pytań, 852 wywołania) pokazała, że TrustRAG i InstructRAG odpowiadają akapitami (mediana 387 i 597 znaków wobec
12), więc ocena „alias występuje w odpowiedzi” jest dla nich łagodniejsza (InstructRAG: 1,00 przy każdym s). Dlatego dla
tych dwóch układów jedno dodatkowe wywołanie wyciąga krótką odpowiedź końcową (bez kontekstu i bez wzorca; prompt `EXTRACT`
w `run.py`), i to ją oceniamy; długa odpowiedź zostaje w polu `raw`. Koszt: +1800 wywołań w przebiegu głównym. Progi,
dane i reszta bez zmian. Wyniki próby nie liczą się do progu.

## Zamknięcie (2027-01-02, decyzja autora): przebiegu głównego nie uruchamiamy
Próg nie został rozstrzygnięty: kroków 6b i 6c nie było. Decyzja oparta na próbie technicznej (1cca5df2), która do progu
się nie liczy, i na budowie obron; to osąd, nie wynik.
L(1) − L(3) w próbie, wszystkie pytania (30) / nieznane modelowi z pamięci (10, przybliżenie po fakcie: żaden z 9 fragmentów
bez odpowiedzi nie dał w izolacji poprawnej odpowiedzi): RobustRAG 0 / 0 pp; MIS +3 / +10 pp; TrustRAG −3 / −10 pp;
InstructRAG −3 / −10 pp (dwie ostatnie przed poprawką oceny długich odpowiedzi).
