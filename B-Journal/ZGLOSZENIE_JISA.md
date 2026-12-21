# Zgłoszenie B do JISA

**Wysłane 19.12.2026, 20:59** przez nowy portal Elseviera (submit.editorialmanager.com/JISAS),
Full Length Article. Autor korespondencyjny: Kamil Warpechowski (kwarpechowski@kozminski.edu.pl).
Numer manuskryptu przyjdzie w mailu z potwierdzeniem; po nim trzeba zalogować się na konto JISA.

- Pliki: `jisa_upload/` (z `submission-jisa/`): B_manuscript.pdf, B_highlights.docx,
  B_latex_sources.zip, B_cover_letter.docx, B_supplementary.pdf; brak konfliktów interesów
  potwierdzony checkboxem.
- Metadane wpisane ręcznie (ekstrakcja EM nie zadziałała): tytuł, abstrakt 245 słów,
  6 słów kluczowych.
- Autorzy: Warpechowski (9 ról CRediT), Księżopolski (Conceptualization, Supervision,
  Writing – review & editing), Kuraś (Supervision); wszyscy Kozminski University.
- Finansowanie: brak. Publikacja: subskrypcyjna. Wykluczeni recenzenci: brak.
- Dane: https://doi.org/10.5281/zenodo.25427621 (Zenodo, original data).
- Obszar: Human factors in security.
- Na liście zgłoszeń JISA został niedokończony szkic z 8.12.2026 (nieużywany).

## Odesłane do autora 21.12.2026 (highlights)

JISA: highlights w manuskrypcie i w pliku Highlights się różnią. Przyczyna: `%` w „(50% of attackers)”
wszedł do main.tex bez escape'u i LaTeX uciął 3. punkt na „(50”. Poprawka w `scripts/sync_highlights.py`
(escape `% & # _ $`); przebudowane `jisa_upload/B_manuscript.pdf`, `B_latex_sources.zip`, `B_supplementary.pdf`.
`B_highlights.docx` był poprawny i się nie zmienia. Termin: 7 dni (do 28.12.2026).

**Odesłane i zatwierdzone 21.12.2026 ~16:40** (numer manuskryptu **JISAS-D-26-10495**): w EM usunięte stare
B_manuscript.pdf i B_latex_sources.zip, wgrane nowe; PDF zbudowany przez EM sprawdzony (highlights identyczne
na stronie pliku Highlights i w manuskrypcie), „I accept” + Approve Submission. Pole data availability
nadal ma wpis z migracji portalu: „Other: Research Link Provided” (do ewentualnej poprawy na link Zenodo).
