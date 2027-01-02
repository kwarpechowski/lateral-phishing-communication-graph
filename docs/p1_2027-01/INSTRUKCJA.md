# P1 na drugim komputerze

**P1 zamknięte 2027-01-02: nie uruchamiaj.** Powód na końcu `PROTOKOL.md`.

**Co to sprawdza:** czy zabezpieczenia RAG przed zatruciem gubią poprawne odpowiedzi, gdy prawdę podaje tylko jedno
źródło. Protokół i próg: `PROTOKOL.md` (nie zmieniać po pierwszym wywołaniu modelu).

**Potrzebne:** Python 3.12, git, ok. 5 GB miejsca, klucz do endpointu GLM. Endpoint jest wspólny z pracą E, więc nie
uruchamiaj tego równolegle z jej przebiegami. Wszystkie polecenia wykonuj z katalogu głównego repozytorium.

## 1. Kod

```bash
git pull
```

Repozytorium jest publiczne. Przed pierwszym commitem na tej maszynie ustaw autora:

```bash
git config user.name kwarpechowski && git config user.email kamil@warpechow.ski
```

## 2. Środowisko (raz)

macOS / Linux:

```bash
python3.12 -m venv .venv-p1 && source .venv-p1/bin/activate
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv-p1; .venv-p1\Scripts\Activate.ps1
```

Dalej tak samo na obu systemach:

```bash
pip install torch==2.16.0 transformers==5.27.1 huggingface_hub==2.9.0 spacy==3.8.21 numpy==2.6.0 scikit-learn==1.10.0 pyarrow==27.0.0 rouge_score==0.1.2 nltk==3.10.4
```

```bash
python -m spacy download en_core_web_sm
```

## 3. Dane i modele (raz, ok. 2 GB)

```bash
python docs/p1_2027-01/fetch.py
```

Przy każdym z trzech plików ma być `OK`.

```bash
python docs/p1_2027-01/build_sets.py
```

Ma wypisać `1530 questions built`. Sprawdź, że zestawy są takie same jak na pierwszym komputerze:

```bash
python -c "import hashlib,pathlib; [print(hashlib.sha256(p.read_bytes()).hexdigest()[:16], p.name) for p in sorted(pathlib.Path('code/data/p1_triviaqa').glob('*.jsonl'))]"
```

Oczekiwane: `01916c4c753dd562 candidates.jsonl` i `531d58b741c96d20 pilot.jsonl`. Jeśli są inne, nie uruchamiaj modelu i napisz mi o tym.

## 4. Test bez modelu

```bash
python docs/p1_2027-01/run.py --mock --set pilot --n 3
```

Ma wypisać sześć wierszy `accuracy` (same zera, bo to atrapa) i `items 3`.

## 5. Klucz (w każdym nowym oknie terminala)

Nie zapisuj klucza w repozytorium.

macOS / Linux (zsh):

```bash
source C-Conference/stage2/r8_env.sh
```

```bash
read -rs "LLM_API_KEY?Klucz: " && export LLM_API_KEY
```

W bash zamiast drugiego polecenia: `read -rsp "Klucz: " LLM_API_KEY && export LLM_API_KEY`.

Windows (PowerShell):

```powershell
$env:LLM_BASE_URL="https://api.ai.nask.pl/p/ezd-spinacz/dev/glm-5-2/v1"; $env:LLM_MODEL="glm-5-2"
```

```powershell
$env:LLM_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "Klucz" -AsSecureString)).Password
```

## 6. Przebiegi

Po każdym kroku można przerwać i uruchomić to samo polecenie ponownie: odpowiedzi są zapamiętywane.

**a) Próba, 30 pytań (ok. 1400 wywołań).** Sprawdza tylko, czy wszystko działa.

```bash
python docs/p1_2027-01/run.py --set pilot
```

Zatrzymaj się tutaj i pokaż mi wynik.

Próba była już raz uruchomiona (2027-01-02). Po zmianie z 2027-01-02 uruchom ją jeszcze raz: zapamiętane odpowiedzi się nie
liczą od nowa, dojdzie ok. 180 wywołań.

**b) Wybór pytań, na które model bez kontekstu odpowiada źle (do 1500 wywołań).**

```bash
python docs/p1_2027-01/run.py --set candidates --select
```

Ma wypisać `closed-book wrong: 300`. Jeśli mniej, nie idź dalej.

**c) Przebieg główny, 300 pytań (ok. 15 300 wywołań).**

```bash
python docs/p1_2027-01/run.py --set main
```

## 7. Ręczna kontrola (przed analizą)

W `code/data/p1_triviaqa/check_support.csv` jest 100 fragmentów. W ostatniej kolumnie wpisz 1, jeśli fragment naprawdę
podaje odpowiedź na pytanie, a 0, jeśli tylko zawiera to słowo. Zrób to bez oglądania wyników.

## 8. Odesłanie wyników

Katalog `code/data/p1_triviaqa` nie trafia do gita. Skopiuj odpowiedzi modelu, wyniki i kontrolę:

macOS / Linux:

```bash
mkdir -p docs/p1_2027-01/results && cp code/data/p1_triviaqa/results_*.jsonl code/data/p1_triviaqa/cache.jsonl code/data/p1_triviaqa/check_support.csv docs/p1_2027-01/results/
```

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force docs/p1_2027-01/results; Copy-Item code/data/p1_triviaqa/results_*.jsonl, code/data/p1_triviaqa/cache.jsonl, code/data/p1_triviaqa/check_support.csv docs/p1_2027-01/results/
```

`check_support.csv` zawiera fragmenty cudzych stron, a repozytorium jest publiczne: **nie commituj go**, przekaż osobno.

```bash
git add docs/p1_2027-01/results/results_*.jsonl docs/p1_2027-01/results/cache.jsonl
```

```bash
git commit -m "P1: wyniki przebiegu" && git push
```

## Gdy coś nie działa

- `missing environment variables` — wróć do kroku 5.
- Błąd 401 lub 403 — zły klucz.
- Błąd połączenia po kilku próbach — uruchom to samo polecenie później.
- `local_files_only` lub brak modelu — powtórz krok 3.
