# Graf, czas i zaufanie — książka dla informatyków

Samodzielna książka (niezależna od rozprawy) o wykrywaniu phishingu ukierunkowanego na grafach organizacji,
uczciwym pomiarze detektorów i atakach na systemy RAG/GraphRAG. Wyniki badań autora służą jako studia przypadków;
liczby pochodzą z plików wyników paczki reprodukcyjnej (przez tekst rozprawy i prac A–F).

- `ksiazka.tex` — plik główny (pięć części, 13 rozdziałów, 2 dodatki); `r*.tex`, `d*.tex` — rozdziały.
- `kod/` — przykłady w Pythonie (numpy, scipy), każdy uruchomiony; wyniki wydrukowane w książce w ramkach
  „Wynik uruchomienia”. Uruchamianie: `cd kod && python3 <plik>.py`.
- `literatura.bib` — kopia bibliografii rozprawy (cytowane wpisy trafiają do książki).
- Budowa: `tectonic ksiazka.tex` → `ksiazka.pdf`.

Przy zmianie kodu przykładów trzeba ponownie wkleić ich wyniki do odpowiednich rozdziałów.
