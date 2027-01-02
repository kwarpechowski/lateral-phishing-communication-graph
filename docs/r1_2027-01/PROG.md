# R1: przerwa od poprzedniego zdarzenia przy wstrzykiwaniu anomalii (2027-01-01, próg zapisany przed pomiarem)
Dane: CollegeMsg (UCI), email-Eu temporal, Enron (daty z nagłówków, 1999–2002). Podział chronologiczny 50/50; do testu 5% anomalii:
losowe pary spoza całego grafu, czas losowany jednostajnie (liczba całkowita) z przedziału testu, jak u Poštuvana (arXiv 2405.18050).
Sonda: czas od poprzedniego zdarzenia w strumieniu (gdziekolwiek w grafie); bez uczenia. 10 ziaren.
Kontrola: czasy anomalii losowane z czasów prawdziwych zdarzeń testu.
**Próg:** AUROC ≥ 0,75 na ≥ 2 z 3 grafów, a w kontroli ≤ 0,60.

## Wynik (2027-01-01): próg spełniony
AUROC sondy (średnia z 10 ziaren), czasy jednostajne / kontrola: CollegeMsg 0,837 / 0,260; email-Eu 0,929 / 0,361;
Enron 0,856 / 0,268. **Kontrola źle zaprojektowana:** skopiowany czas prawdziwego zdarzenia daje przerwę 0 anomalii albo
oryginałowi, więc odwrócona sonda też rozdziela klasy (0,64–0,74). Próg ≤ 0,60 spełniony tylko formalnie; uczciwą
naprawą byłoby zastępowanie zdarzenia (anomalia przejmuje jego miejsce), niesprawdzone.
Zakres: dotyczy protokołów z czasem losowanym jednostajnie (2405.18050, 2603.01841, SDGAD wg przeglądu), nie rodziny TADDY
(bez czasów). Nie porównano z detektorami z tych prac.
