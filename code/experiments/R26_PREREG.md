# R26_PREREG — alarm na poziomie kampanii

Status: **ZAAKCEPTOWANE przez autora 23.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą kodu.

Data projektu: 23.12.2026. Maszyna: M1 Pro, `code/.venv-r18`, `PYTHONHASHSEED=0`, jeden wątek na proces.

## Po co

R25: przy jednym fałszywym alarmie na 1000 wiadomości ocena pojedynczych wiadomości wykrywa 35% kampanii
w kaskadzie domyślnej i najwyżej 3% w reżimach skrytych (K ≤ 3). Sprawdzamy, czy łączenie słabych sygnałów
z powiązanych wiadomości w jeden przypadek wykrywa więcej kampanii **przy tym samym nakładzie analityka**.

Projekt powstał po obejrzeniu wyników R25. Dlatego przebiegi używają nowych ziaren, a reguła sukcesu i reguła
stopu są ustalone tutaj.

## Metoda (stała, bez strojenia)

1. **Wynik bazowy wiadomości:** LightGBM (jak w poprzednich przebiegach) na sklejonych cechach wolumetrii, wolumetrii
   z oknem i kontekstu; `z = logit(p) − logit(prewalencja w treningu)`.
2. **Kandydaci:** 5% wiadomości o najwyższym `z` w ocenianym zbiorze (bez etykiet).
3. **Przypadek:** spójna składowa kandydatów z tego samego okna 4 kubełków (24 h, okna rozłączne); dwie
   wiadomości są połączone, gdy mają wspólne konto.
4. **Wynik przypadku:** suma dodatnich `z` jego wiadomości.

Porównujemy trzy sposoby pokazywania analitykowi:

| | Jednostka | Kolejność |
|---|---|---|
| **B0** (dotychczasowy) | wiadomość | `z` |
| **B1** (samo grupowanie) | przypadek | największe `z` w przypadku |
| **P** (proponowany) | przypadek | suma dodatnich `z` |

**Jednakowy nakład.** Budżet liczymy w **legalnych wiadomościach, które trafiają przed analityka**, nie w
liczbie alarmów: `b` na 1000 legalnych. Przypadki przyjmujemy od najwyższego wyniku, dopóki zawarte w nich
legalne wiadomości mieszczą się w budżecie (ostatni ułamkowo, w wartości oczekiwanej, jak w
`analysis/a_incident.py`). Duży przypadek nie może więc „kupić” wykrycia za darmo. Kampania jest wykryta, gdy
przyjęty przypadek (dla B0: wiadomość) zawiera choć jedno jej zdarzenie. Miara: odsetek wykrytych kampanii przy
`b = 1`; opisowo `b = 5` i `10`.

## Dane i podział

**Graf studyjny** (generator `exp_r15`: kaskada domyślna oraz skryty K = 1, 2, 3, blast). Trening na **osobnej
symulacji** (ziarno `300 + i`), ocena na całym tygodniu ataku symulacji o ziarnie `200 + i`, `i = 0…39`. Żadne
zdarzenie ani kampania nie są wspólne; kampanie testowe są pełne (nie obcięte do ofiar testowych). Konta są te
same w obu symulacjach, a cechy nie zawierają tożsamości.

**Grafy SNAP** (`CollegeMsg`, `email-Eu-core`; generator R24, blast i skryty emp): trening na zdarzeniach z
pierwszej połowy osi czasu, ocena na drugiej; kampanie zaczynające się w pierwszej połowie są tylko w treningu,
pozostałe tylko w teście. Ziarna 200–219.

Kontrole: ta sama procedura z wynikiem bazowym (a) z samego numeru kubełka i (b) losowym. Opisowo: baza =
sama wolumetria; kandydaci 2% i 10%; okno 2 i 8 kubełków. Te warianty **nie** zmieniają werdyktów.

## Hipotezy (b = 1; sparowane po ziarnach, bootstrap 5000, 95% CI)

- **H26-1:** kaskada domyślna: P − B0 ≥ 0,10 (estymata) i dolna granica CI > 0.
- **H26-2:** skryty blast: P − B0 ≥ 0,10 i dolna granica CI > 0.
- **H26-3:** skryty K = 3: P − B0 > 0 (dolna granica CI).
- **H26-4:** P − B1 > 0 (dolna granica CI) w tych reżimach z H26-1…H26-2, w których P − B0 > 0 — czyli zysk
  pochodzi z sumowania dowodów, a nie z samego grupowania.
- **H26-5:** SNAP, blast i skryty: P − B0 > 0 (dolna granica CI), każdy graf i reżim osobno.
- **H26-6 (kontrola konstrukcji):** przy wyniku losowym i przy samym numerze kubełka górna granica CI
  różnicy P − B0 ≤ 0,02 (kaskada domyślna i blast).
- **Opis:** K = 1 i 2 (spodziewamy się, że zostaną niewidoczne: jedna–dwie wiadomości na konto); liczba i
  wielkość przypadków; odsetek wiadomości ataku w przyjętych przypadkach.

## Reguła sukcesu i stopu

**Sukces:** (H26-1 lub H26-2) **i** H26-4 w tym samym reżimie **i** H26-6. Wtedy metoda wchodzi do artykułu jako
wkład, razem z reżimami, w których nie działa.

**Porażka:** wysyłamy obecny audyt. Nie zmieniamy parametrów, grupowania ani miary i nie liczymy drugi raz.
Wynik negatywny zapisujemy w repozytorium.

## Ryzyka znane przed przebiegiem

- Kandydaci obejmują 5% wiadomości; atak, którego wiadomości mają niski wynik bazowy, nie wejdzie do żadnego
  przypadku. Dla K ≤ 2 to prawdopodobne.
- Przy wspólnych kontach składowe mogą zlewać legalny ruch w duże przypadki; liczenie budżetu w wiadomościach
  karze to, ale może też przekreślić zysk.
- Ataki pozostają wstrzyknięte; R26 nie odpowiada na ten zarzut.
- Sumowanie dowodów wzdłuż powiązanych zdarzeń nie jest nową ideą (grupowanie alertów, łańcuchy dostawców,
  Hopper). Przed tekstem sprawdzimy literaturę; nowość ograniczy się do tego zastosowania i pomiaru.

## Koszt

Tylko LightGBM, bez GNN. Spodziewam się minut; zmierzę na ziarnie 99 przed pełnym przebiegiem.
