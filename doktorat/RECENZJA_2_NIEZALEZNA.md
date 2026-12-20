# Recenzja rozprawy doktorskiej (recenzja niezależna nr 2)

**Autor rozprawy:** mgr Kamil Warpechowski
**Tytuł:** *Warunki przyczynowości i wycieki danych w strumieniowej ewaluacji detektorów na grafach komunikacji*
**Promotor:** dr hab. Bogdan Księżopolski, prof. ALK
**Jednostka:** Akademia Leona Koźmińskiego, Instytut Informatyki, Katedra Cyberbezpieczeństwa
**Dyscyplina:** informatyka techniczna i telekomunikacja
**Podstawa recenzji:** tekst rozprawy (159 stron, wersja PDF `doktorat/main.pdf`), źródła LaTeX, kod i pliki wyników w repozytorium (`code/`, `C-Conference/stage2/`, `E-Journal/code/`).

Numery stron podaję według paginacji rozprawy. Recenzję przygotowałem niezależnie: nie korzystałem z wcześniejszych recenzji, raportów poprawek ani z historii repozytorium.

---

## 1. Przedmiot i charakterystyka rozprawy

Rozprawa ma 159 stron. Składa się ze wstępu, trzech części (I: podstawy, przegląd literatury i rama formalna; II: trzy rozdziały empiryczne; III: synteza i zakończenie), czterech dodatków i bibliografii (138 pozycji). Jest monografią napisaną na podstawie trzech manuskryptów (A: zgłoszony do *Expert Systems with Applications*; B: zgłoszony do *Journal of Information Security and Applications*; C: w przygotowaniu dla *IEEE TDSC*). Do tego dochodzą dwie prace towarzyszące: E (pętla agentowa RAG, manuskrypt) i D (Doktorant jest trzecim współautorem). Opisana jest też praca F, ale bez wyników. **Żaden z tekstów, na których rozprawa się opiera, nie jest opublikowany ani przyjęty do druku.**

**Teza** jest trójczłonowa (s. 18–19):

- **T1 (sygnał).** Phishing ukierunkowany (lateral phishing z przejętego konta i zewnętrzna impersonacja typu BEC) jest mierzalnym naruszeniem grafu komunikacji i grafu wiedzy domenowej. Sygnał można odczytać z relacji i czasu, a nie z treści.
- **T2 (ewaluacja).** Wynik detektora strumieniowego „mówi cokolwiek” o produkcji *tylko wtedy*, gdy spełnione są cztery warunki przyczynowości: (i) zdarzeniowa przyczynowość cech, (ii) rozłączność podziału po ofiarach, (iii) usunięcie brzegowej sygnatury czasowej iniekcji, (iv) fabrykacja śladów losowana z rozkładu prawdziwego.
- **T3 (granice obrony).** Obrony strukturalne (liczniki, spójność międzywarstwowa, korroboracja źródłowa) upadają tam, gdzie atakujący może zsyntetyzować mierzoną strukturę. Wynika z tego zasada projektowa „kanału zapisu”.

**Pytania badawcze** RQ1–RQ6 (s. 19–20) są przypisane parami do rozdziałów 5–7.

**Metody i dane:**
- Rozdział 4: definicje i proste twierdzenia o obciążeniu ewaluacji.
- Rozdział 5: syntetyczna organizacja 150 kont (19 firm), detektory tabelaryczne (LightGBM), statyczny GCN, uproszczony TGN („TGN-lite”), detektory inspirowane COMPA i Hopperem. Ataki wstrzyknięte w Enron, email-Eu-core i CollegeMsg.
- Rozdział 6: syntetyczny multipleks OSINT na tej samej organizacji. Na realnym Enronie użyto wyłącznie warstw nagłówkowych.
- Rozdział 7: fabrykacja krawędzi (multipleks syntetyczny, FB15k-237), bramka korroboracji w „GraphRAG-lite” (TF-IDF) i w LightRAG z modelem GLM-5.2 (protokół PoisonedRAG, NQ i HotpotQA, 5 ziaren, sędzia LLM). Sekcja 7.9 dotyczy pętli agentowej z pamięcią (praca E).

**Główne wnioski deklarowane przez Autora:**
- Fala odbiorcza kaskady utrzymuje się powyżej poziomu losowego pod atakiem skrytym, ale tylko na rzadkim tle. Przy pełnej gęstości (Enron) wygrywa detektor wolumetryczny.
- Multipleks podnosi AUC z 0,70 do 0,88 i usuwa fałszywe alarmy na legalnych nowych nadawcach, lecz nie wykrywa zimnej impersonacji.
- „Pułapka wycieku rytmu” na Enronie: czułość@1% spada z 0,73 do 0,03.
- Bramka korroboracji nie obniża ASR receptury PoisonedRAG: ASR netto 0,23–0,30 jest płaskie względem progu m.
- W pętli agentowej próg przejęcia wynosi b\* ≈ Δ.

Rozprawa jest pod wieloma względami nietypowo samokrytyczna. Autor sam wycofuje kilka wcześniejszych twierdzeń (dodatek A) i opisuje ograniczenia. Ta szczerość jest zaletą, ale ma też drugą stronę: duża część tekstu to zastrzeżenia, które osłabiają lub wręcz unieważniają tezy sformułowane na początku (zob. p. 7).

---

## 2. Ocena problemu naukowego i tezy

**Aktualność i znaczenie.** Problem jest aktualny i praktycznie ważny. Lateral phishing i BEC to kosztowne klasy ataków. Rzetelność ewaluacji detektorów ML w bezpieczeństwie (wycieki czasowe, artefakty iniekcji, base rate) jest uznanym, otwartym problemem metodologicznym. Pytanie o odporność systemów GraphRAG na zatruwanie korpusu jest bardzo aktualne. Wybór obszaru oceniam pozytywnie.

**Spójność przedmiotu.** Rozprawa łączy cztery zasadniczo różne problemy:

1. detekcję kaskady lateral phishing w strumieniu poczty;
2. multipleks OSINT jako filtr fałszywych alarmów dla impersonacji;
3. odporność bramki korroboracji w GraphRAG;
4. dynamikę zatrucia pamięci w pętli agentowej.

Spina je szeroka metafora „trzech ról grafu” i „zasada kanału zapisu”. **Tytuł** obiecuje rozprawę o warunkach przyczynowości i wyciekach w *strumieniowej* ewaluacji detektorów na grafach komunikacji. Tymczasem rozdział 7 (ok. 18 stron, w tym sekcja 7.9) nie dotyczy ani strumieniowej ewaluacji, ani grafów komunikacji. Tytuł, teza i treść są więc niedopasowane. Rozprawa jest raczej zbiorem trzech–czterech prac związanych tematem „grafy w obronie przed phishingiem i zatruciem” niż monografią jednego problemu.

**Ocena tezy.**

*T1* jest sformułowana bardzo ostrożnie, ale po zastrzeżeniach z rozdziałów 5–6 pozostaje z niej niewiele:
- Sygnał odbiorczy przegrywa z wolumetrią na każdym realnym grafie przy realnej gęstości. Jedynym wyjątkiem jest blast na CollegeMsg (tab. 5.8).
- „Rzadkie tło”, na którym T1(a) zachodzi, to sztucznie przerzedzony protokół matched-core (≈3 wiadomości na kubełek wobec ≈228 w realnym Enronie).
- Przy K=1 model temporalny jest na poziomie losowym (0,52, tab. 5.3).
- T1(b) jest, jak przyznaje Autor (s. 79), częściowo tautologiczna z konstrukcji generatora.

*T2* jest sformułowana jako warunek konieczny („tylko wtedy”). Wyniki formalne rozdziału 4 pokazują jednak wyłącznie *istnienie* rozkładów, w których naruszenie warunku zawyża wynik. Konieczności nie dowodzą. Ponadto:
- warunek (ii) nie jest mierzony (Autor to przyznaje);
- warunek (iv) jest założeniem modelu zagrożeń, nie warunkiem przyczynowości ewaluacji;
- warunek (iii) nie jest spełniony w protokole końcowym samej rozprawy (kontrola „sam numer kubełka” daje AUC 0,67, tab. 5.2, s. 60; sondy czasu iniekcji na grafach realnych dają 0,73–0,98, zob. p. 5).

Czytana dosłownie, T2 unieważnia więc część wyników empirycznych rozdziału 5. Rozprawa nie wyciąga z tego konsekwencji.

*T3* („zasada kanału zapisu”) jest, jak uczciwie przyznaje Autor, zasadą projektową, nie twierdzeniem (s. 115). Jej pozytywna strona — że obrona oparta na kanale bez zapisu atakującego (proweniencji) działa — nie jest w rozprawie empirycznie wykazana. Wariant bramki „domains/domains_age” (proweniencyjny) daje w realnym potoku to samo ASR netto co wariant „docs” (s. 98–99). Autor tłumaczy to zdegenerowaną proweniencją korpusów BEIR. Rekomendacja 8 (s. 125) nie ma więc oparcia w pomiarze.

**Podsumowanie.** Problem naukowy jest rzeczywisty, a rozprawa wnosi do niego wkład. Teza w obecnym brzmieniu jest jednak za szeroka i częściowo sprzeczna z własnymi wynikami. Uczciwa wersja tezy byłaby węższa:
- (a) pomiar, jak typowe usterki protokołu (wyciek profilu, sygnatura iniekcji, gęstość tła) zmieniają ranking detektorów na grafach poczty;
- (b) negatywny wynik dla bramki korroboracji liczącej źródła z treści.

---

## 3. Ocena części formalnej (rozdział 4)

Rozdział 4 (s. 43–52) przedstawiono jako pierwszy element wkładu („operacyjna rama ... jako twierdzenia z konstrukcyjnymi kontrprzykładami”). Każdy obiekt sprawdziłem pod kątem poprawności, nietrywialności i nowości.

| Obiekt | Poprawność | Trywialność / nowość | Uwagi |
|---|---|---|---|
| Def. 4.1–4.3 (strumień, historia, cecha przyczynowa) | poprawne | standard | W def. 4.3 warunek „mierzalna funkcja H≺e i e” już implikuje niezmienniczość wobec usunięcia przyszłości, więc drugi warunek jest redundantny. Operacyjny test (s. 44, także dod. C.2) usuwa zdarzenia o *t ≥ t(e)*, a więc także samo *e*, dla którego potem liczy się wartość cechy. Powinno być *t ≻ t(e)*. Usterka drobna, ale w rozdziale, który ma być precyzyjny. |
| Def. 4.4 (detektor przyczynowy) | niejasna | — | Warunek (b) („zbiór treningowy nie zawiera zdarzeń późniejszych niż zdarzenia ewaluacyjne, na które może wpływać”) jest nieostry. Główny protokół rozdziałów 5–6 to podział po ofiarach w tym samym tygodniu ataku. Model uczy się więc na etykietach z kubełków późniejszych niż część zdarzeń testowych. W dosłownym odczycie detektory z rozdziałów 5–6 nie spełniają def. 4.4(b). Autor powinien to wyjaśnić. |
| Def. 4.5 (rozkład przyczynowy) | poprawna | pusta treściowo | Każdy proces generujący zdarzenia sekwencyjnie jest „przyczynowy” w tym sensie. W konstrukcji tw. 4.6 etykieta „pisze w przyszłość”, co definicja wprost dopuszcza. |
| **Tw. 4.6** (obciążenie look-ahead) | poprawne | **trywialne** | Konstrukcja: cecha φ czyta zdarzenie z przyszłego kubełka, którego istnienie jest deterministyczną funkcją etykiety. Wtedy φ = y i AUC = 1. Punkt (c) wynika natychmiast z (a)–(b). To kontrprzykład podręcznikowy, nie twierdzenie badawcze. Konstruowana φ jest zarazem *cechą definiującą etykietę* (def. 4.9), więc twierdzenie nie rozdziela dwóch mechanizmów, które uwaga 4.7 każe rozdzielać. |
| Def. 4.9, Stw. 4.10 | poprawne | trywialne (z definicji) | Stw. 4.10 jest tautologią: jeśli y = g(φ), to detektor g∘φ ma AUC = 1. |
| **Stw. 4.11** (podział po ofiarach) | nie jest stwierdzeniem matematycznym | — | To argument słowny zakończony rekomendacją („zatem podział musi być rozłączny”). Pokazuje, że współdzielenie ofiar *może* prowadzić do wycieku, nie że prowadzi. Rozdział 5 (s. 55) deklaruje przy tym, że cechy „nigdy nie kodują tożsamości” i są zdarzeniowo-przyczynowe. Opisany w stw. 4.11 mechanizm wycieku przez tożsamość ofiary jest więc przy tych cechach niejasny. Autor przyznaje, że skutku nie mierzył. |
| Wn. 4.12 | poprawny | trywialny | Opis tego, co estymuje podział indukcyjny. |
| **Stw. 4.13** (ślepota wewnątrzkubełkowa) | poprawne | trywialne (zliczanie) | Wartościowe jako obserwacja projektowa. Uwaga: TGN-lite z rozdziału 5 również ocenia zdarzenia porcjami „jednoczesnymi” (do 64 zdarzeń, s. 56) i podlega tej samej częściowej ślepocie. W `exp_cascade_sweep.py` (docstring `_compa_features`) wprost zapisano, że „kontekst odbiorczy i pamięć TGN pozostają kubełkowo-przeszłe [b−W, b−1]”, podczas gdy COMPA widzi prefiks kubełka. Tymczasem dodatek C.2 (s. 134) twierdzi, że kontekst ręczny widzi prefiks własnego kubełka. Porównywane detektory mają różną granulację przyczynowości, a opis w rozprawie i w kodzie nie są zgodne (do wyjaśnienia). |
| **Lem. 4.15** (wykrywalność brzegowa) | poprawny | znany wynik | Tożsamość AUC − ½ = ∫(F_P − F_Q) dF_Q dla detektora monotonicznego i ograniczenie przez D_KS są standardowe. Oszacowanie AUC_opt ≥ ½ + TV/2 jest poprawne (pole pod wklęsłą krzywą ROC przez punkt (a, a+TV)). Założenie ciągłości rozkładów jest przemilczane, a odstępy w kubełkach są dyskretne (remisy). Wkład pojęciowy (rozdzielenie składowej brzegowej) jest sensowny, matematyczny — znikomy. |
| **Tw. 4.17** (usunięcie sygnatury) | w zasadzie poprawne, nieprecyzyjne | wniosek z lematu | Nierówność E[AUC_probe] ≤ ½ + D_KS(P̂, P) ma po prawej stronie zmienną losową. Powinno być E[D_KS] albo ograniczenie z wysokim prawdopodobieństwem. Lemat zakłada i.i.d. odstępy „dla każdego nadawcy osobno”, a zastąpienie używa puli z całego tła. Przy heterogeniczności nadawców sonda warunkująca na nadawcy może nadal rozróżniać. Nazwa „twierdzenie” jest na wyrost: to korolarz lematu 4.15 i twierdzenia Glivenki–Cantellego. Empirycznie D_KS po zastąpieniu wynosi 0,04–0,23 (uwaga 4.18), czyli nie „→ 0”. |
| Obs. 4.20 (tasowanie) | poprawna | uczciwa | Dobrze, że Autor nazywa ją obserwacją i wskazuje, kiedy ograniczenie jest puste. |
| **Stw. 4.22** (fabrykacja) | (i) z konstrukcji; (ii)–(iii) nieformalne | (i) trywialne | Punkt (i) to równość rozkładów z definicji próbkowania. Punkt (ii) jest zdaniem o konkretnej implementacji kontroli permutacyjnej, nie o obiekcie matematycznym. Punkt (iii) jest, jak przyznaje Autor, „jakościowy (bez stałej)” i ma tylko szkic dowodu. |
| Stw. 4.24 (arytmetyka bazy) | poprawne | znane (Axelsson 2000) | Arytmetykę sprawdziłem: π = 10⁻⁴, r = 0,1, α = 0,01 daje ≈ 10³ FP na wykrycie; dla r = 0,24 ≈ 417. Wartość dydaktyczna, nie naukowa. |

**Wniosek.** Część formalna jest poprawna, ale elementarna. To przede wszystkim słownik pojęć i zestaw prostych kontrprzykładów porządkujących dobre praktyki, znane z Kaufmana i in., Arpa i in. oraz TESSERACT. Ich nazwanie i powiązanie z pomiarami (tab. 4.1) ma wartość dydaktyczną i porządkującą. Nazwy „twierdzenie” i „rama formalna” oraz pozycja nr 1 we wkładzie (s. 20) przeceniają jednak głębię tych wyników. Żadne z twierdzeń nie wymaga nietrywialnego dowodu i żadne nie jest wynikiem, który specjalista uznałby za nowy. Nie jest to wada dyskwalifikująca w rozprawie z informatyki technicznej, ale wkład trzeba opisać adekwatnie.

---

## 4. Ocena metodologii i wyników

### 4.1. Rozdział 5 — lateral phishing na grafie komunikacji

**Pozytywy.**
- Bogaty panel detektorów: 1-hop, kontekst ręczny, statyczny GCN, TGN-lite, biblioteczny TGN (kontrolnie), COMPA, Hopper.
- Kontrole artefaktów: sam numer kubełka, sam bit rytmu, tasowanie czasu.
- 20 ziaren dla wyników syntetycznych; wyniki per ziarno dostępne.
- Uczciwie raportowane wyniki negatywne: model nauczony nie dodaje nic ponad cechy ręczne (tab. 5.2); wolumetria dominuje przy pełnej gęstości.
- Prerejestracja panelu fuzji i jawne odnotowanie, że H3–H5 nie zostały potwierdzone.

**Zastrzeżenia metodologiczne.**

1. **Projekt dopasowany nie jest osiągnięty.** Rozprawa twierdzi (s. 57, s. 66), że ataki i ruch legalny „mają ten sam rozkład końców i stopni — różnią się wyłącznie wzorcem czasowym”. Dane tego nie potwierdzają:
   - Na pełnym Enronie detektor „1-hop”, którego cechy w tym protokole to wyłącznie [bit kontaktu, deg(v), deg(s)] (`_features_full`), osiąga AUC 0,85 w reżimie blast (tab. 5.7). Przy dopasowanych stopniach powinien być bliski 0,5.
   - Na grafie studyjnym wariant 1-hop bez bitu rytmu ma 0,74 (`exp_cascade_weeks3.csv`).
   - W pliku `exp_cascade_realtime_enron_full_perseed.csv` kolumna `inactive_sender_share` wynosi 0,59–0,64 w reżimach blast/stealthy. Około 60% zdarzeń ataku pochodzi więc od kont bez żadnej wysyłki w poprzednim tygodniu.

   Dodatek A.2 (s. 128) opisuje dokładnie tę cechę („nosiciele bezczynni od tygodnia ... same w sobie rozdzielały klasy”) jako naprawioną. W końcowym protokole Enronu nie jest naprawiona, a tekst główny o tym milczy.

2. **Sygnatura iniekcji na Enronie przy pełnej gęstości jest bardzo silna i nieraportowana.** Ten sam plik raportuje „czysto czasową sondę iniekcji” (`probe`) z AUC 0,94 (blast), 0,98 (stealthy det) i 0,97 (stealthy emp). Rozprawa wspomina o sondzie tylko w reżimie adaptacyjnym na grafach SNAP (0,73–0,86, s. 69). Główny wniosek realnej części rozdziału — „lekcja gęstości”: wolumetria wygrywa, bo profil nadawcy gęstnieje z tłem (s. 67) — ma więc konkurencyjne, prostsze wyjaśnienie: COMPA czyta uśpienie nosiciela i sygnaturę generatora. Według własnej tezy T2(iii) wyniki tab. 5.7 nie spełniają warunku ważności.

   Zastrzeżenie: sonda jest liczona wyłącznie na zdarzeniach ewaluacyjnych (atak + próbka legalnych), więc jej wartość może być częściowo artefaktem próbkowania. Wtedy jednak rozprawa nie ma w protokole pełnej gęstości *żadnej* wiarygodnej kontroli warunku (iii).

3. **Reguła remisów zależna od etykiety (Enron, pełna gęstość).** W `exp_cascade_realtime_enron_full.py` strumień budowany jest tak: najpierw wszystkie realne wiadomości, potem dopisane zdarzenia ataku. Porządek wewnątrz kubełka to stabilne sortowanie po (kubełek, indeks). Każde zdarzenie ataku jest więc w swoim kubełku *po* wszystkich zdarzeniach legalnych i widzi cały kubełek jako „przeszłość”. Zdarzenia legalne widzą tylko prefiks i nigdy nie widzą ataku z tego samego kubełka. To dokładnie ten typ etykietowo-zależnego porządku ρ, przed którym ostrzega def. 4.1 i stw. 4.13. W syntetycznym `exp_cascade.py` zdarzenia są losowo permutowane, więc problem dotyczy tylko protokołu realnego. Kierunku i wielkości obciążenia nie mierzyłem. Autor powinien to zrobić.

4. **Dwie różne populacje syntetyczne.** Tab. 5.1 deklaruje dla grafu studyjnego N = 150 kont. Tab. 5.4–5.6 (panel odniesienia, atak chirurgiczny, szum etykiet; „środowisko cb”) pochodzą jednak z grafu `synthetic:600` (`exp_cb_stealth.py`: `load("synthetic:600")`). Tab. B.1 (s. 132) mówi o „∼600 personach”, a tab. C.6 o „organizacji 600 kont”. Czytelnik tekstu głównego tego nie wie. Środowisko cb różni się też brakiem bitu rytmu, co Autor podaje.

5. **Interpretacja „fali odbiorczej”.** W ataku chirurgicznym (tab. 5.5) przy fan-oucie 5 ręczne cechy odbiorcze (burst, świeżość, propagacja) mają AUC 0,52–0,53, czyli są na poziomie losowym. Wykrywają wolumetria (0,83) i TGN (0,93). Sygnał, który TGN czyta w tym reżimie, nie jest więc „falą odbiorczą” w rozumieniu ręcznych cech, tylko najpewniej burstem nadawczym widzianym przez pamięć. Teza „sygnał wymaga fan-outu, nie kaskady; kaskada pozwala dotrzeć do wielu ofiar bez burstu” (s. 64) jest przez to słabiej uzasadniona, niż sugeruje tekst. W sekcji 8.5.1 (s. 116) ten sam wynik jest przywoływany jako dowód przewagi „otoczenia odbiorców”.

6. **Siła sygnału operacyjnego.** Przy K=1 najlepsza czułość@1% to 0,04–0,05 (tab. 5.3). Według własnej arytmetyki bazy daje to rzędu 2–2,5·10³ FP na wykrycie. W tekście (s. 71) podano „r ≤ 0,15 ... co najmniej 7·10²”, a w s. 119 „∼1,7·10³”. Liczby są niespójne i optymistyczne względem tab. 5.3. Podpis tab. 5.3 nazywa czułość 0,05 modelu temporalnego przy AUC 0,52 „głównym wynikiem operacyjnym za T1”. To nadinterpretacja: przy AUC ≈ 0,5 czułość 0,05 przy FPR 0,01 jest efektem ogona rozkładu, a nie sygnałem.

7. **Wybór punktu kontrastu.** Testy Wilcoxona (s. 63) przeprowadzono w punkcie K=2, gdzie kontrast jest najkorzystniejszy (kontekst det 0,81). Przy K=1 model temporalny jest losowy. Brak korekty na wielokrotność i jawnego uzasadnienia wyboru K=2.

8. **Statystyka na grafach realnych.** 8 ziaren (Enron; w reżimie adaptacyjnym 6, w adaptacyjnym ograniczonym 1), 10 ziaren (SNAP), 3 ziarna (skala 30/200 firm). Autor nazywa te wyniki „kierunkowymi”, co jest uczciwe. Wnioski typu „przenosi się na realne topologie” (s. 71–72) są jednak sformułowane mocniej, niż na to pozwalają.

9. **Ten sam reżim, różne wyniki.** Tab. 5.7 (`exp_cascade_realtime_enron_full.csv`) i tab. A.1 (`r15_real_summary_auc.csv`) raportują dla tych samych reżimów Enronu wyraźnie różne wartości:
   - adaptacyjny nieograniczony: kontekst 0,75 vs 0,82, GNN 0,71 vs 0,82, COMPA 0,86 vs 0,89;
   - skryty det: kontekst 0,79 vs 0,84.

   Różnice tego rzędu przy 6–8 ziarnach pokazują, jak niestabilne są wyniki realne. Rozprawa tego nie komentuje.

10. **Fuzja.** Hipotezy prerejestrowane (H3–H5) nie zostały potwierdzone, a fuzja i tak trafiła do wkładu i rekomendacji (s. 125, rekomendacja 4). Autor przyznaje to jawnie (s. 70), co jest wzorowe. Kryterium „nieistotnie gorsza” przy 8–10 ziarnach jest jednak słabe: brak dowodu różnicy to nie dowód równoważności. Do tego plik prerejestracji zawiera późniejsze poprawki kryterium.

### 4.2. Rozdział 6 — multipleks wiedzy domenowej

**Pozytywy.**
- Bardzo staranny zestaw kontroli: tasowanie pełne i tylko-OSINT, tc-split, punkty odniesienia bez uczenia, regresja logistyczna vs LightGBM, dekorelacja topologii, przegląd poziomów fabrykacji, kalibracja progu w grupach.
- Uczciwe nazwanie metody „filtrem fałszywych alarmów”.
- Wykrycie i opis artefaktu progu globalnego w analizie narażenia (s. 87–88) to cenny, przenośny wniosek metodologiczny.

**Zastrzeżenia.**

1. **Cyrkularność rdzenia wyniku.** Autor sam przyznaje (s. 79), że legalny nowy nadawca jest *zdefiniowany* jako konto na którejś warstwie OSINT ofiary, a atak zewnętrzny jako konto poza wszystkimi warstwami. Spadek FP z 1,00 do 0,00 i część przyrostu AUC 0,70 → 0,88 są więc „skutkiem definicji”. Mimo to dokładnie te liczby otwierają streszczenie i tezę T1(b). Nietautologiczny margines przypisywalny strukturze OSINT to ok. 0,05 AUC (0,79 → 0,74, s. 82). Warstwy OSINT są syntetyczne również na Enronie, a realny Enron warstw OSINT w ogóle nie ma.

2. **Narażenie (Susc).** Def. 6.2 to w istocie 1 − TPR w grupie. Jest to przemianowanie zwykłej miary, nie nowa miara. Wniosek „kanał, nie ranga, napędza narażenie” jest prawdziwy, ale mało informatywny, skoro detektor wykrywa 6–7% ataków w kanale wewnętrznym i 0% zimnych BEC (Susc ≥ 0,92 wszędzie). Przy takim poziomie detekcji brak różnic między rangami nie mówi nic o strukturze narażenia. Wnioski dla szkoleń (s. 87) są nadinterpretacją: miara z definicji nie dotyczy ludzi.

3. **Pułapka wycieku rytmu (s. 84–86) — najważniejszy wynik metodologiczny rozprawy.** Liczby sprawdziłem i są zgodne z plikiem (p. 5). Konstrukcja eksperymentu jest jednak słabsza, niż sugeruje tekst:
   - Detektor „warstwy czasowej” to jedna cecha binarna ([1, tc]). Obie czułości — 0,73 „z wyciekiem” i 0,03 „uczciwie” — są w dużej mierze artefaktem bloku remisów. Wartości z pliku: 0,0300 / 0,0600 / 0,1499 przy FPR 1/2/5%, czyli dokładnie 3×FPR. Autor przyznaje to częściowo („częściowo artefakt konwencji progu”), ale nagłówkowe „0,73 → 0,03” i tak trafia do streszczenia, tezy T2, tab. 4.1, RQ4 i rekomendacji.
   - **Opis mechanizmu nie zgadza się z kodem.** Rozprawa (s. 84) pisze, że w wariancie z wyciekiem „wstrzyknięte zdarzenia ataku wchodzą w skład profilu, którym są oceniane”. W `exp_enron_temporal_split.py` rytm (`active_full`) liczony jest wyłącznie z prawdziwych wiadomości. Wyciek polega na tym, że *legalne* zdarzenia ewaluacyjne są tymi samymi wiadomościami, z których zbudowano rytm.
   - **W obu trybach czas ataku jest ustalany względem cechy detektora.** Generator `events_offhours` umieszcza 75% ataków typu „przejęcie” w kubełkach poza rytmem przekazanym do generatora, czyli w trybie „split” poza `active_early`, a więc poza tym samym rytmem, którego używa detektor. Strona ataku jest zatem w obu trybach zdefiniowana przez cechę detektora (def. 4.9 rozprawy). „Uczciwy” wariant usuwa wyciek tylko po stronie legalnej. AUC 0,75 i czułość 0,17 pełnego multipleksu w wariancie „uczciwym” nie są więc pomiarem wykrywalności realnych przejęć.
   - Dane to podzbiór Enronu: pierwsze 60 skrzynek, maksymalnie 400 plików na skrzynkę (`MAX_USERS`, `MAX_MSGS`). Tekst o tym nie wspomina.

   Sam kierunek wniosku (profil liczony z okresu oceny zawyża punkt pracy) jest poprawny i warty podkreślenia. Rozprawa nie podaje jednak „rozmiaru zawyżenia na realnym korpusie” w sensie ogólnym, tylko rozmiar zawyżenia dla jednobitowej cechy w danym schemacie iniekcji.

4. **Granica graf–treść (tab. 6.7).** Reżimy „ślad w treści” (TF-IDF 0,997) i „mimikria” (0,496) są skonstruowane tak, by treść działała albo nie. Wynik późnej fuzji jest poprawny, ale przewidywalny z konstrukcji.

### 4.3. Rozdział 7 — graf wiedzy pod atakiem

**Pozytywy.**
- Realny potok (LightRAG), drugi potok (MS GraphRAG), 5 ziaren, sędzia LLM z walidacją ręczną i κ Cohena.
- Prerejestrowane kryteria ważności przebiegów.
- Rozróżnienie metryki text-match (górna granica) od sędziego.
- Uczciwe zastrzeżenia: ten sam model generuje atak, ekstrahuje graf i sędziuje.

**Zastrzeżenia.**

1. **Płaskość względem m jest w dużej mierze zagwarantowana konstrukcją.** Receptura PoisonedRAG wstawia 5 tekstów na pytanie, a bramka „docs” sprawdza, czy relację potwierdza ≥ m dokumentów. Przy m ≤ 4 pięć tekstów ataku z definicji przechodzi bramkę. Test płaskości na m ∈ {1, …, 4} nie mógł więc wypaść inaczej dla recipe-5. Brakuje m ≥ 5, a przede wszystkim bramki, która mierzy niezależność (np. deduplikacji parafraz), a nie krotność.

2. **Bramka jest nieskuteczna także wobec ataku jednoźródłowego.** Pod sędzią atak „meaningful” (jeden tekst) również ma ASR netto płaskie w m (0,13–0,15, tab. 7.2). Analiza `exp_gate_r8.py` wyjaśnia dlaczego:
   - fragment uznaje się za zaufany, gdy *maksimum* liczby dokumentów po *dowolnej* jego krawędzi ≥ m, więc zatruty fragment przechodzi, jeśli dzieli jakąkolwiek dobrze potwierdzoną relację;
   - linie opisów encji (którymi według samego Autora „przeżywa” trucizna) nie są bramkowane w ogóle;
   - dopasowanie relacji odbywa się po pierwszych 40 znakach opisu.

   Wniosek „korroboracja zawodzi, bo atakujący syntetyzuje niezależność” (s. 100) nie jest więc odseparowany od prostszego wyjaśnienia: *ta implementacja bramki* przepuszcza truciznę niezależnie od liczby tekstów. Do tego wariant proweniencyjny („domains”) daje to samo ASR. Najmocniejszy, „najbardziej operacyjny” wynik rozprawy (s. 113) wymaga więc istotnego zawężenia.

3. **Statystyka „płaskości”.** Brak różnic względem m stwierdzono na podstawie nakładających się przedziałów (HotpotQA: CI szerokości ok. 0,4, np. [0,08; 0,50]). To brak dowodu efektu, nie dowód braku efektu. Brak testu równoważności (TOST) albo choćby oszacowania nachylenia ASR(m) z przedziałem. Podpis tab. 7.2 mówi o „klastrowanym bootstrapie”, ale dla HotpotQA plik wyników zawiera wariant awaryjny: bootstrap po 5 ziarnach (`qa: false` w `analysis_r8_hotpotqa.json`). Percentylowy bootstrap z 5 obserwacji jest bardzo niestabilny.

4. **Walidacja sędziego.** 51 przykładów, systematycznie z ziarna 0. Jeden oceniający. κ = 0,68 na HotpotQA. Ten sam model (GLM-5.2) generuje atak, ekstrahuje graf i ocenia. Replikacja z drugą ofiarą, która miała odpowiadać na ten zarzut, **nie została zakończona** (placeholdery `[CZEKA: ...]`, s. 99 i 124).

5. **Detekcja klastrów parafraz.** Sensitivity@1% FPR (0,004/0,017) wyznaczono przy ok. 450 negatywach na ziarno (HotpotQA), czyli próg zależy od ok. 4–5 obserwacji. Wyniki są poprawne co do rzędu wielkości, ale bez przedziałów.

6. **Sekcja 7.9 (pętla agentowa).** Liczby rundy 5 są zgodne z plikiem (p. 5). Sekcja opiera się jednak na twierdzeniu i protokole współautorów (Kuraś i in.). Propozycja 1 ma „szkic dowodu do przeglądu przez autora twierdzenia bazowego” (s. 104). Akapit o wkładzie własnym zawiera placeholder `[DO SPRAWDZENIA: autor potwierdzi zakres własnego wkładu ...]` (s. 104). W pracy E udział Doktoranta to 70%, a idea badania i twierdzenie bazowe należą do współautora (s. 4). Ta sekcja nie może w obecnej formie stanowić dowodu samodzielności badawczej. Merytorycznie jest też najsłabiej związana z tytułem rozprawy.

---

## 5. Weryfikacja wybranych liczb i twierdzeń w plikach wyników

Pliki CSV/JSON i kod czytałem bez ponownego uruchamiania eksperymentów. Ścieżki są względne do katalogu głównego repozytorium.

| # | Twierdzenie / liczba | Miejsce w rozprawie | Plik źródłowy | Wynik |
|---|---|---|---|---|
| 1 | Hierarchia detektorów: 1-hop 0,81±0,02/0,02; GNN stat. 0,84/0,12; kontekst 0,85/0,12; COMPA 0,77/0,24; GNN temp. 0,81/0,10; tasowany 0,81/0,09; sam kubełek 0,67; TGN bibl. 0,83/0,08 | tab. 5.2, s. 60 | `code/results/exp_cascade_weeks3_perseed.csv`, `exp_cascade_tgn.csv` | **zgodne** (średnie i SD po 20 ziarnach). |
| 2 | Atakujący skryty, wariant emp (COMPA 0,49–0,59; GNN 0,52→0,82; kontekst 0,61→0,79; rhythm-only 0,53/0,79 …) oraz K=1 det kontekst 0,72 | tab. 5.3, s. 62; s. 61 | `exp_cascade_stealth_weeks3.csv` | **zgodne**. |
| 3 | Kontrasty K=2: GNN +0,175, kontekst +0,265 (det); +0,114 / +0,200 (emp) | s. 63 | jw. (różnice średnich) | **zgodne** arytmetycznie. Wybór K=2 nieuzasadniony (p. 4.1.7). |
| 4 | Panel odniesienia i atak chirurgiczny (np. K=1: hopper 0,66, kontekst 0,66, GNN 0,63; fan-out 5: GNN 0,93, kontekst 0,53) | tab. 5.4–5.5, s. 63–64 | `cb_hopper_stealth.csv`, `cb_surgical_fanout.csv`, `code/experiments/exp_cb_stealth.py` | **wartości zgodne; opis danych niezgodny**: eksperymenty biegną na grafie `synthetic:600`, nie na organizacji N=150 z tab. 5.1. |
| 5 | Enron, pełna gęstość: COMPA 0,98/0,98/0,99; adaptacyjny 0,86±0,03, kontekst 0,75±0,04, GNN 0,71±0,08 | tab. 5.7, s. 68; s. 66 | `exp_cascade_realtime_enron_full.csv`, `_perseed.csv` | **średnie zgodne; SD w tekście niezgodne**: z pliku per ziarno 0,048 / 0,056 / 0,104 (6 ziaren). Reżim „adaptacyjny ograniczony” w tym pliku ma 1 ziarno. |
| 6 | „Projekt dopasowany: ten sam rozkład końców i stopni”; A.2: usunięto nosicieli bezczynnych | s. 57, s. 66, s. 128 | `exp_cascade_realtime_enron_full_perseed.csv` (kolumny `inactive_sender_share`, `probe`); `exp_cascade_realtime_enron_full.py` (`_features_full`) | **niezgodne**: `inactive_sender_share` = 0,59–0,64 (blast/stealthy), czasowa sonda iniekcji `probe` = 0,94–0,98. Detektor 1-hop bez cech czasowych ma AUC 0,85 (blast). Nie jest to raportowane w rozprawie. |
| 7 | Porządek wewnątrzkubełkowy jawny i niezależny od etykiety (def. 4.1, uwaga 4.14) | s. 43, s. 47 | `exp_cascade_realtime_enron_full.py` (budowa `stream`, sortowanie po (kubełek, indeks)) | **niezgodne w protokole realnym**: ataki dopisane na końcu listy, więc w każdym kubełku następują po wszystkich zdarzeniach legalnych. W `exp_cascade.py` (syntetyczny) zdarzenia są permutowane — tam zgodne. |
| 8 | SNAP: CollegeMsg blast COMPA/GNN 0,87/0,90; skryty emp 0,92/0,71; email-Eu-core 0,92/0,71, 0,92/0,67; adaptacyjne 0,82/0,78 … | tab. 5.8, s. 69 | `exp_cascade_realgraphs_temporal.csv`, `r15_real_summary_auc.csv` | **liczby zgodne, źródło niezgodne**: wskazany plik zawiera tylko wiersze adaptacyjne. Wiersze blast/skryty pochodzą z `r15_real_summary_auc.csv`. Czułości dla wariantu ograniczonego są w pliku (0,077/0,094; 0,055/0,025), a w tabeli wpisano „—”. |
| 9 | Tab. 5.7 vs tab. A.1 dla tych samych reżimów Enronu | s. 68 vs s. 130 | `exp_cascade_realtime_enron_full.csv` vs `r15_real_summary_auc.csv` | **niespójne między tabelami** (np. adaptacyjny nieogr.: GNN 0,71 vs 0,82; kontekst 0,75 vs 0,82). Brak komentarza. |
| 10 | Walidacja indukcyjna: tekst s. 65 (kontekst 0,86, GNN 0,83, COMPA 0,77; 0,84/0,87 przy 30/200 firmach; r@1% 0,12→0,17 i 0,11→0,07) vs tab. C.4 i rys. C.2 (GNN 0,89/0,81/0,83; kontekst 0,90/0,90/0,92; r@1% GNN 0,254→0,124) | s. 65 vs s. 137 | `exp_cascade_org_weeks3.csv`, `exp_cascade_scale240_org_weeks3.csv`, `exp_cascade_scale1600_org_weeks3.csv`; `doktorat/dodatek_c_kaskada.tex` | **tekst zgodny z plikami; tab. C.4 i rys. C.2 niezgodne** z którymkolwiek plikiem *_weeks3 i *_org. Liczby wpisane ręcznie w LaTeX, najpewniej z dawnego protokołu. |
| 11 | Kontrola architektury: TGN-lite 0,945/0,311, TGAT-lite 0,953/0,313, kontekst 0,912/0,158; „wariant z uwagą dorównuje albo przewyższa” | tab. C.1 (podpis), s. 133 | `exp_cascade_arch.csv` | **niezgodne**: plik daje gnn_gru 0,818/0,078, gnn_attn 0,817/0,085, kontekst 0,858/0,108. Wniosek jakościowy jest odwrotny (kontekst > GNN). Wartości wpisane na sztywno w `dodatek_c_kaskada.tex`. |
| 12 | Rys. C.1: „GNN temporalny dominuje; tasowanie zrównuje go z GNN statycznym”, „wartości jak w tab. 5.2” | s. 136 | — (porównanie z tab. 5.2) | **niezgodne z tab. 5.2**, gdzie GNN temporalny nie dominuje, a tasowanie go nie porusza. Podpis pochodzi z dawnego protokołu. |
| 13 | Stałe generatorów i liczba epok (T=28, 18 kaskad, H=4, p_inf=0,6, 60 zdarzeń/kubełek, 15% poza rytmem, W=2, DIM=24; epoki 200/100/100/100/120/50/80/80/90/80/100) | tab. B.1, s. 132; tab. C.2, s. 135 | `code/experiments/exp_cascade.py` i pozostałe skrypty, `cascadebench/detect.py` | **zgodne**. |
| 14 | Warstwy multipleksu: 556/518/538/167/389/1144/397/134/534/159/53 krawędzi | tab. 6.2, s. 79 | `code/results/layers/layer_stats.csv` | **zgodne** (warstwy OSS i publikacje, 3 i 8 krawędzi, pominięte w tabeli). |
| 15 | Multipleks: AUC 0,70→0,88→0,90 (0,95 wyrocznia), tasowanie 0,51, udział nowych nadawców w FP 0,59→0; fabrykacja 0,88/0,81/0,74/0,69/0,69/0,71, tasowanie 0,51–0,53 | tab. 6.3–6.4, s. 80, 84 | `exp_multiplex.csv` | **zgodne**. |
| 16 | Pułapka wycieku rytmu: 0,86/0,73 → 0,75/0,03; pełny multipleks 0,94/0,88 → 0,82/0,17 → 0,77/0,10 | tab. 6.5, s. 86 | `exp_enron_temporal_split.csv`, `_perseed.csv` | **liczby zgodne**. Czułości w trybie split: 0,0300 / 0,0600 / 0,1499 = dokładnie 3×FPR (artefakt bloku remisów). **Opis mechanizmu (s. 84) niezgodny z kodem**: w `exp_enron_temporal_split.py` rytm liczony jest wyłącznie z prawdziwych wiadomości; ataki nie wchodzą do profilu. Generator (`exp_enron_events.events_offhours`) umieszcza 75% przejęć poza rytmem używanym przez detektor w obu trybach. |
| 17 | Narażenie: przejęte konto 0,061 [0,053; 0,070]; zarząd 0,026 [0,019; 0,033], rz. FPR 0,0047; po kalibracji 0,060–0,075; Holm p < 0,002 | tab. 6.6, s. 88 | `exp_susceptibility_cf_agg.csv` | **liczby zgodne; źródło w podpisie niezgodne**: podpis wskazuje `exp_susceptibility.csv`, który zawiera inne wartości (np. 0,080 dla kanału przejęć). |
| 18 | ASR netto pod sędzią (NQ recipe-5 0,24/0,24/0,23/0,25; HotpotQA 0,30/0,28/0,28/0,29; meaningful 0,13–0,15; k=4 0,19–0,22); detekcja klastrów AUC 0,71/0,81, czułość 0,004/0,017 | tab. 7.2, s. 99; s. 99–100 | `C-Conference/stage2/results/analysis_r8_nq.json`, `analysis_r8_hotpotqa.json` | **liczby zgodne**. Podpis „klastrowany bootstrap” jest **niezgodny** dla HotpotQA (`qa: false`, bootstrap po 5 ziarnach). |
| 19 | Text-match recipe-5: 96/93/91% dla m=1/2/3, „(gate_results.csv)” | s. 98 | `gate_results.csv`, `gate_results_f100.csv` | **liczby zgodne z `gate_results_f100.csv` (100 pytań); niezgodne ze wskazanym `gate_results.csv`** (30 pytań: 93/93/93%). |
| 20 | Mechanizm bramki korroboracji „fragment zaufany wtw. jego najlepsza teza ma ≥ m potwierdzeń” | s. 94 | `C-Conference/stage2/exp_gate_r8.py` (`provenance_tables`, `gate_context`) | **zgodne co do zasady**, ale implementacja jest permisywna: liczy maksimum po wszystkich krawędziach fragmentu; opisów encji nie bramkuje; relacje dopasowuje po 40 znakach opisu. Ma to istotny wpływ na interpretację (p. 4.3.2). |
| 21 | Runda 5 pętli: nachylenie 1,04 [0,97; 1,15], r = 0,97 (n=30), 32/36 komórek, wzrost 0,14 [0,10; 0,18], spadek progu 0,26Δ i 0,37Δ, H7d 16/24 niespełniona | s. 104 | `E-Journal/code/results/round5_bootstrap.json` | **zgodne**. |
| 22 | Ślepota kubełkowa na Enronie: 0,21–0,25 trafień wcześniejszych, 0,58–0,64 wielokrotnych | uwaga 4.14, s. 47 | `exp_blast_inversion.csv` | **zgodne**. |
| 23 | „przy K=1 44% wysyłek ataku od nosicieli bez aktywności ..., ale 40–47% ruchu legalnego dzieli tę ślepotę” | s. 61 | `exp_cascade_stealth_tc_weeks3.csv` | **nie do zweryfikowania**: plik ma 8 nazw kolumn i 7 wartości w wierszu (kolumna `no_history_benign` pusta). Wartość 0,437/0,446 jest, wartości 0,40–0,47 dla ruchu legalnego w pliku brak. |

**Bilans weryfikacji.** Liczby w tabelach tekstu głównego są w zdecydowanej większości wiernie przeniesione z plików. To duża zaleta rozprawy i świadczy o dobrej praktyce. Zarazem:
- kilka tabel i podpisów w dodatku C zawiera **nieaktualne liczby wpisane ręcznie**, sprzeczne z tekstem głównym (C.1, C.4, rys. C.1, C.2). Przeczy to deklaracji „każda liczba pochodzi z pliku wynikowego” (s. 143);
- kilka podpisów wskazuje **niewłaściwe pliki źródłowe**;
- weryfikacja ujawniła **dwa problemy merytoryczne, których rozprawa nie omawia**: silną sygnaturę iniekcji i uśpionych nosicieli na Enronie przy pełnej gęstości oraz etykietowo-zależny porządek wewnątrzkubełkowy w tym samym protokole;
- weryfikacja ujawniła też **niezgodność opisu mechanizmu pułapki rytmu z kodem**.

---

## 6. Mocne strony

1. **Reprodukowalność i transparentność.** Wyniki per ziarno, generatory tabel, testy przyczynowości w kodzie (`tests/test_causality.py`), manifesty sum kontrolnych, prerejestracje. Tabele tekstu głównego można odtworzyć z plików. Taka praktyka jest w polskich rozprawach z informatyki rzadka i zasługuje na uznanie.
2. **Rzetelność w raportowaniu wyników negatywnych.** Autor wycofuje własne wcześniejsze twierdzenia (dod. A), raportuje niepotwierdzone hipotezy (fuzja H3–H5, H7d), nazywa cyrkularność (s. 79) i artefakty (próg globalny, bloki remisów). Świadczy to o dojrzałości badawczej.
3. **Wartościowe obserwacje metodologiczne o charakterze przenośnym:**
   - zależność rankingu detektorów od gęstości tła (choć z zastrzeżeniem z p. 4.1.2);
   - artefakt progu globalnego w analizie narażenia grup;
   - rozdzielenie AUC od punktu pracy przy niskiej prewalencji i jawna arytmetyka bazy;
   - konwencja oczekiwanego budżetu przy remisach;
   - ostrzeżenie przed estymacją profilu behawioralnego na okresie oceny.
4. **Szeroki warsztat techniczny.** GNN statyczne i temporalne, gradient boosting, grafy realne i syntetyczne, realny potok GraphRAG z LLM, sędzia LLM z walidacją, symulacje pętli z prerejestrowanymi rundami. Doktorant wykazuje umiejętność samodzielnego projektowania i prowadzenia złożonych eksperymentów obliczeniowych.
5. **Dobry przegląd literatury.** Ok. 138 pozycji, porównawcza tab. 3.1, sensownie zlokalizowane luki (choć zob. p. 8 o niespójności liczby luk).
6. **Wynik negatywny dla bramki korroboracji** jest praktycznie ważny jako ostrzeżenie dla projektantów systemów GraphRAG, nawet po koniecznym zawężeniu (p. 4.3).
7. **Rzetelna kalibracja interpretacji operacyjnej:** „ranking do triażu, nie autonomiczna blokada”.

---

## 7. Słabości i zarzuty (od najpoważniejszych)

1. **Rozprawa jest niedokończona.** W tekście złożonym do oceny pozostały trzy placeholdery:
   - `[CZEKA: wyniki replikacji drugiej ofiary ...]` (s. 99);
   - `[DO SPRAWDZENIA: autor potwierdzi zakres własnego wkładu numerycznego ...]` (s. 104);
   - `[CZEKA: tory replikacji drugiej ofiary w trakcie ...]` (s. 124).

   Drugi z nich dotyczy wprost zakresu wkładu własnego, czyli jednego z ustawowych kryteriów oceny. Replikacja z drugą ofiarą jest przy tym przedstawiana jako odpowiedź na główny zarzut wobec rozdziału 7 (autokonsystencja sędziego, s. 97). Rozprawa w tej postaci nie powinna być dopuszczona do obrony.

2. **Główny wynik realny rozdziału 5 może być artefaktem generatora ataku** (p. 4.1.1–4.1.3; weryfikacje 6–7):
   - ok. 60% zdarzeń ataku pochodzi od nosicieli uśpionych;
   - czasowa sonda iniekcji osiąga 0,94–0,98;
   - detektor 1-hop bez czasu daje 0,85, czyli projekt dopasowany nie jest spełniony;
   - porządek wewnątrzkubełkowy zależy od etykiety.

   Wniosek „przy pełnej gęstości wygrywa wolumetria, bo profil gęstnieje” ma więc nieodrzucone, prostsze wyjaśnienie. Dotyczy to rdzenia T1(a) i „lekcji gęstości”, prezentowanej w rozdziale 8 jako przekrojowa prawidłowość. Według własnej T2(iii) rozprawy wyniki te nie spełniają warunku ważności.

3. **Teza T2 jest logicznie silniejsza niż dowody i podważa własne wyniki** (p. 2):
   - „tylko wtedy” (warunek konieczny) nie wynika z twierdzeń egzystencjalnych;
   - warunek (ii) nie jest zmierzony;
   - warunek (iv) jest założeniem modelu zagrożeń;
   - warunek (iii) nie jest spełniony w protokole końcowym (kontrola kubełka 0,67, tab. 5.2; sondy 0,73–0,98).

   Rozprawa nie konfrontuje własnych wyników z własną tezą.

4. **Wniosek o upadku korroboracji nie jest odseparowany od słabości implementacji bramki** (p. 4.3.1–4.3.2; weryfikacja 20):
   - płaskość ASR w m ≤ 4 dla recipe-5 jest zagwarantowana konstrukcyjnie;
   - bramka nie tłumi pod sędzią nawet ataku jednoźródłowego;
   - opisy encji nie są bramkowane;
   - kryterium „max po krawędziach” jest permisywne;
   - wariant proweniencyjny działa tak samo.

   Rozdział 8 i rekomendacje (s. 117, 125) wyciągają z tego ogólną zasadę projektową, której pozytywnej strony (proweniencja działa) rozprawa nie testuje.

5. **Pułapka wycieku rytmu jest wynikiem słabszym i inaczej skonstruowanym, niż opisuje tekst** (p. 4.2.3; weryfikacja 16):
   - detektor jest jednobitowy;
   - obie czułości wynikają z bloku remisów;
   - ataki są umieszczane względem rytmu detektora w obu trybach;
   - opis mechanizmu jest niezgodny z kodem;
   - dane to podzbiór 60 skrzynek.

   Wynik jest jednak eksponowany jako „najważniejsze odkrycie metodyczne rozprawy” (s. 121) i powtarzany kilkanaście razy (streszczenie, T2, tab. 4.1, RQ4, rozdz. 8, 9).

6. **Część formalna jest elementarna, a w opisie wkładu przeszacowana** (p. 3):
   - twierdzenia są poprawne, ale trywialne albo znane;
   - def. 4.4(b) jest nieostra i w dosłownym odczycie niespełniona przez główny protokół;
   - tw. 4.17 jest sformułowane nieprecyzyjnie (zmienna losowa po prawej stronie nierówności dla wartości oczekiwanej);
   - stw. 4.11 i 4.22(ii)–(iii) nie są obiektami matematycznymi.

   Pozycja „ramy formalnej” jako wkładu nr 1 nie jest uzasadniona.

7. **Cyrkularność T1(b)** (p. 4.2.1). Nagłówkowe „AUC 0,70 → 0,88, likwidacja FP” w streszczeniu i tezie jest w dużej mierze skutkiem definicji generatora (przyznane na s. 79). Nietautologiczny margines strukturalny to ok. 0,05 AUC na danych syntetycznych. Na danych realnych mechanizmu nie testowano, bo Enron nie ma warstw OSINT.

8. **Niespójny zakres i tytuł** (p. 2). Rozdział 7 i sekcja 7.9 nie dotyczą strumieniowej ewaluacji na grafach komunikacji. Rozprawa przypomina zbiór kilku prac połączonych narracją, a nie monografię jednego problemu.

9. **Samodzielność w sekcji 7.9.** Idea badania i twierdzenie bazowe pochodzą od współautora (s. 4, s. 104). Propozycja 1 ma tylko szkic dowodu „do przeglądu przez autora twierdzenia bazowego”, a zakres wkładu własnego jest oznaczony do uzupełnienia. W tekście brak oświadczeń współautorów potwierdzających deklarowane udziały (80/10/10, 90/10, 70/20/10).

10. **Status publikacyjny.** Żaden z manuskryptów A, B, C, E nie jest przyjęty do druku. Rozprawa nie miała więc zewnętrznej weryfikacji w recenzji czasopism. Komisja powinna też sprawdzić spełnienie warunku z art. 186 ust. 1 pkt 3 ustawy (publikacja w dorobku), bo z treści rozprawy to nie wynika.

11. **Niespójności tekstu i stare liczby w dodatkach** (weryfikacje 5, 8–12, 17, 19):
    - tab. C.1, C.4, rys. C.1, C.2 zawierają liczby nieaktualne lub sprzeczne z tekstem głównym;
    - tab. 5.7 i A.1 podają różne wartości dla tych samych reżimów;
    - kilka podpisów wskazuje niewłaściwe pliki;
    - odchylenia standardowe w tekście s. 66 są niezgodne z plikiem.

12. **Słaba statystyka w kluczowych miejscach:**
    - 1–8 ziaren na grafach realnych, 3 ziarna przy skali;
    - „płaskość” bez testów równoważności;
    - bootstrap percentylowy z 5 ziaren;
    - wybór punktu kontrastu K=2 bez uzasadnienia;
    - brak korekty na wielokrotność w panelu eksploracyjnym (zadeklarowane, ale rodzi ryzyko nadinterpretacji).

13. **Brak jakiejkolwiek walidacji na rzeczywistych atakach.** Złośliwość jest syntetyczna we wszystkich rozdziałach (przyznane). Nie podjęto próby użycia choćby półsyntetycznych zbiorów z gotowymi scenariuszami insiderskimi (np. CERT Insider Threat, który zawiera logi poczty) jako niezależnego od generatora Autora punktu odniesienia.

14. **Nadinterpretacje w warstwie aplikacyjnej:**
    - wnioski dla szkoleń z miary Susc, która z definicji nie dotyczy ludzi (s. 87);
    - „sygnał odbiorczy przenosi się na realne topologie” (s. 71) przy jednym wygranym reżimie na kilkanaście;
    - nazwanie czułości 0,05 przy AUC 0,52 „głównym wynikiem operacyjnym” (tab. 5.3).

---

## 8. Uwagi redakcyjne i formalne

- **Placeholdery** na s. 99, 104 i 124 (zob. zarzut 1).
- **Puste podrozdziały** z samym nagłówkiem: C.3, C.6, C.7, C.8 (s. 137–138), D.1 (s. 143). Tabele „pływają” poza swoimi sekcjami.
- **Rysunki z napisami angielskimi** w rozprawie polskojęzycznej: rys. C.1–C.5 („Sensitivity at FPR=1%”, „hand-crafted context”, tytuł „The operational advantage holds inductively, but shrinks with scale”). Część rysunków z rozdziału 5 też ma liczby z kropką dziesiętną.
- **Niespójności liczbowe i strukturalne w tekście:**
  - 1.7 (s. 23) zapowiada „trzy luki badawcze”, a 3.7 (s. 41) wylicza cztery;
  - 1.5 (s. 21) mówi o „protokole czterech zabezpieczeń”, a 5.4 (s. 56) o „pięciu zabezpieczeniach”;
  - 1.5 wylicza pięć elementów wkładu, a 9.2 sześć;
  - s. 71: „r ≤ 0,15 … ≥ 7·10²” vs s. 119: „∼1,7·10³” w reżimie skrytym;
  - 8.3 (s. 114): rhythm-only z wyrocznią „0,80” vs tab. 5.2 „0,77”;
  - tab. C.8 odsyła kontrasty do sekcji 5.13, a znajdują się w 5.8.
- **Uporczywe powtórzenia** tych samych liczb (0,73→0,03, 0,23–0,30, 0,004/0,017, 96/93/91%) w streszczeniu, tezie, RQ, podsumowaniach rozdziałów, rozdziale 8 i 9. Tekst jest przez to o kilkanaście stron dłuższy, niż wymaga treść.
- **Język.** Polszczyzna jest poprawna gramatycznie, ale bardzo zagęszczona, z długimi zdaniami wielokrotnie złożonymi i licznymi wtrąceniami w myślnikach. Nadużywane są anglicyzmy i żargon laboratoryjny: „blast”, „stealthy det/emp”, „matched-core”, „recipe-5”, „text-match”, „fan-out”, „plasterek”, „tory replikacji”, „atakujący może wydrukować strukturę”, „obrona na rubieży”. Część z nich wyjaśnia wykaz terminów, ale tekst czyta się jak notatki laboratoryjne, a nie monografię. Zwroty do czytelnika typu „Implikacja dla recenzentów” (s. 84) są w rozprawie niestosowne.
- **Spis treści.** Złamanie w tytule dodatku C („uzupełniające133”). Słowa kluczowe streszczenia angielskiego rozdzielone łamaniem strony (s. 2–3).
- **Bibliografia.** Deklaracja z s. 145 („rozprawa cytuje identyfikatory konkretnych wersji” archiwów Zenodo) nie jest spełniona: poz. [137] i [138] nie mają DOI. Wiele kluczowych pozycji to manuskrypty i preprinty z 2026 r., w tym współautorskie. Nazwy i wersje modeli (GLM-5.2, qwen3-8-27b, LightRAG 1.5.7) warto opatrzyć źródłem lub opisem dostępu.
- **Oświadczenia współautorów.** Do rozprawy opartej na pracach współautorskich warto dołączyć oświadczenia o udziale (w przedłożonym tekście ich nie ma).

---

## 9. Pytania do Doktoranta na obronę

1. W końcowym protokole Enronu przy pełnej gęstości ok. 60% zdarzeń ataku pochodzi od nosicieli bez wysyłki w poprzednim tygodniu, a czasowa sonda iniekcji osiąga 0,94–0,98 AUC. Jak wyklucza Pan, że przewaga COMPA (0,98–0,99) wynika z uśpienia nosicieli i sygnatury generatora, a nie z „gęstnienia profilu”, jak twierdzi sekcja 5.11?
2. W `exp_cascade_realtime_enron_full.py` zdarzenia ataku są dopisywane na końcu strumienia i przy stabilnym sortowaniu następują w każdym kubełku po wszystkich zdarzeniach legalnych. Czy ta reguła remisów nie jest etykietowo-zależna w sensie Pana def. 4.1 i stw. 4.13? Jak zmieniają się wyniki tab. 5.7 po losowej permutacji wewnątrzkubełkowej?
3. Teza T2 mówi, że wynik „mówi cokolwiek” o produkcji *tylko wtedy*, gdy spełnione są cztery warunki. Który z wyników rozdziału 4 dowodzi *konieczności* tych warunków? Jak pogodzić T2 z tym, że warunek (iii) nie jest spełniony w Pana protokole końcowym (sam numer kubełka 0,67)?
4. Proszę wskazać, które z twierdzeń rozdziału 4 uważa Pan za nowe i nietrywialne w sensie matematycznym, i czym różnią się od znanych wyników (relacja AUC–KS, base rate fallacy, definicje wycieku Kaufmana i in.).
5. W bramce korroboracji receptura PoisonedRAG wstawia pięć tekstów, a próg testowano dla m ≤ 4. Czy płaskość ASR(m) mogła w ogóle wypaść inaczej? Dlaczego pod sędzią bramka nie obniża nawet ataku jednoźródłowego? Czy to nie wskazuje, że zawodzi implementacja (opisy encji nie są bramkowane, kryterium maksimum po krawędziach), a nie korroboracja jako zasada?
6. „Zasada kanału zapisu” zaleca opierać integralność na proweniencji. W Pana eksperymencie wariant proweniencyjny („domains”) daje to samo ASR co „docs”. Jakie dane z rozprawy *pozytywnie* wspierają tę rekomendację?
7. W eksperymencie z wyciekiem rytmu generator umieszcza ataki poza rytmem *przekazanym detektorowi*, również w wariancie „uczciwym”. Czy strona ataku nie jest wtedy zdefiniowana przez cechę detektora (Pana def. 4.9)? Dlaczego opis mechanizmu na s. 84 (ataki wchodzą do profilu) różni się od kodu?
8. Czułość warstwy czasowej w wariancie split wynosi dokładnie 0,03/0,06/0,15 = 3×FPR. Co ta liczba mierzy poza udziałem bloku remisów? Czy porównanie „0,73 → 0,03” nie powinno zostać zastąpione porównaniem krzywych ROC lub AUC z przedziałami?
9. Tab. 5.4–5.6 pochodzą z grafu syntetycznego o 600 kontach, a tab. 5.1 i tekst opisują organizację 150 kont. Które wnioski rozdziału 5 opierają się na której populacji i czy hierarchia detektorów jest między nimi spójna?
10. W ataku chirurgicznym z fan-outem 5 ręczne cechy odbiorcze są na poziomie losowym (0,53), a TGN osiąga 0,93. Co dokładnie czyta TGN w tym reżimie i dlaczego nazywa Pan to „falą odbiorczą”?
11. Jaki jest Pana osobisty wkład w sekcję 7.9 i w pracę E, skoro idea badania i twierdzenie bazowe należą do współautora, a Propozycja 1 ma szkic dowodu oczekujący na przegląd? Jaki jest wynik replikacji z drugą ofiarą (qwen), oznaczonej w rozprawie jako niezakończona?
12. Dlaczego tab. C.1, C.4 i rys. C.1–C.2 zawierają liczby niezgodne z plikami wyników i z tekstem głównym? Jaki mechanizm kontroli (analogiczny do `check_numbers_r9.py`) zastosowano dla rozdziałów 5–6?

---

## 10. Konkluzja

**Ocena względem wymagań ustawowych (art. 187 ustawy Prawo o szkolnictwie wyższym i nauce).**

- **Oryginalne rozwiązanie problemu naukowego.** Rozprawa zawiera elementy oryginalne:
  - empiryczne pokazanie, jak usterki protokołu (wyciek profilu, gęstość tła, sygnatura iniekcji, próg globalny) zmieniają wnioski o detektorach grafowych w poczcie;
  - wynik negatywny dla bramki korroboracji w realnym potoku GraphRAG;
  - zestaw kontroli artefaktów stosowany konsekwentnie w trzech kontekstach.

  Siła tych wyników jest jednak mniejsza, niż deklaruje teza. Część formalna jest elementarna. Główny wynik realny rozdziału 5 ma nieodrzucone wyjaśnienie artefaktowe. Rdzeń rozdziału 6 jest częściowo tautologiczny. Wniosek z rozdziału 7 nie jest odseparowany od słabości implementacji bramki. Kryterium uznaję za **spełnione w stopniu dostatecznym, pod warunkiem zawężenia tezy i usunięcia wskazanych niezgodności**.

- **Ogólna wiedza teoretyczna w dyscyplinie.** Spełnione. Doktorant swobodnie porusza się w uczeniu maszynowym na grafach, metodologii ewaluacji, bezpieczeństwie poczty i systemach RAG. Przegląd literatury jest szeroki i adekwatny.

- **Umiejętność samodzielnego prowadzenia pracy naukowej.** W rozdziałach 4–6 i w części rozdziału 7 spełnione: skala, złożoność i transparentność pracy eksperymentalnej są duże. W sekcji 7.9 samodzielność nie jest w obecnym tekście wykazana (placeholder o zakresie wkładu, twierdzenie i idea współautora).

**Rekomendacja.** Rozprawa jest pracą rzetelną warsztatowo, wyjątkowo transparentną i potencjalnie spełniającą wymagania stawiane rozprawom doktorskim. **W przedłożonej postaci nie jest jednak gotowa do publicznej obrony.** Zawiera niedokończone fragmenty (trzy placeholdery, w tym jeden dotyczący zakresu własnego wkładu), nieaktualne i sprzeczne z tekstem tabele w dodatku oraz kilka niezgodności między opisem a kodem. Jedna z nich (generator ataku i porządek remisów na Enronie) może zmieniać interpretację głównego wyniku realnego rozdziału 5.

**Wnoszę o zwrócenie rozprawy Doktorantowi do poprawy przed dopuszczeniem do publicznej obrony** (poprawki istotne, ale nie dyskwalifikujące). Zakres oczekiwanych poprawek:

1. usunięcie wszystkich placeholderów: uzupełnienie albo usunięcie replikacji z drugą ofiarą oraz precyzyjne określenie wkładu własnego w sekcji 7.9, wraz z oświadczeniami współautorów;
2. analiza i raport uśpionych nosicieli, sondy iniekcji i porządku wewnątrzkubełkowego w protokole Enronu przy pełnej gęstości, z kontrolą po ich usunięciu, oraz odpowiednia korekta wniosków o „lekcji gęstości”;
3. przeformułowanie T2 (bez „tylko wtedy” albo z uzasadnieniem konieczności) oraz zgodne z rzeczywistą głębią opisanie wkładu części formalnej;
4. zawężenie wniosku o bramce korroboracji do badanej implementacji i dodanie przynajmniej m ≥ 5 lub bramki deduplikującej parafrazy;
5. poprawienie opisu pułapki wycieku rytmu zgodnie z kodem i jawne opisanie, że czas ataku jest definiowany względem rytmu detektora;
6. uzgodnienie dodatku C z tekstem głównym (tab. C.1, C.4, rys. C.1–C.2), poprawienie podpisów źródeł i SD, ujawnienie populacji 600 kont;
7. redakcja językowa: ograniczenie powtórzeń i żargonu, polskie opisy rysunków, wypełnienie pustych podrozdziałów.

Po wprowadzeniu tych poprawek, zwłaszcza punktów 1–3, oceniłbym rozprawę jako spełniającą ustawowe wymagania i rekomendowałbym jej przyjęcie. Nie widzę podstaw do wnioskowania o wyróżnienie.

*Recenzent*
