# Test lustrzany — uruchomienie na tym komputerze

Zasady: `PREREG_LUSTRO.md`. Przebieg pyta o klucz OpenRouter w terminalu; klucza nie zapisuje.

| Model | Komenda | Koszt (szacunek) | Zatrzymanie przy |
|---|---|---|---|
| M5, Llama-3.1-8B | `./mirror_or.sh M5` | ok. 1–2 USD | 3 USD |
| M4, GPT-4o-mini | `./mirror_or.sh M4` | ok. 5 USD | 10 USD |
| M2, Qwen3-30B-A3B | `./mirror_or.sh M2` | ok. 8 USD | 15 USD |

Limit kosztu działa osobno dla przesiewu i dla rozmów. Po przerwaniu ta sama komenda wznawia. Skrypt sam robi lokalny commit listy pytań, zanim ruszą rozmowy.

Potem:
1. przeczytać `data/lektura_lustro_M5.md` (20 rozmów) i potwierdzić: `python mirror.py confirm --model M5 --by "imię i nazwisko"`;
2. `.venv/bin/python mirror_detect.py embed --model M5`;
3. `.venv/bin/python mirror_detect.py run --model M5` (wymaga też potwierdzonej lektury głównych rozmów i kompletu 3 060 rozmów danego modelu).
