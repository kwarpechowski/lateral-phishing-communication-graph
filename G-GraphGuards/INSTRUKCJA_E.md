# Wersja E — uruchomienie na tym komputerze

Zasady: `PREREG_E.md`. Skrypt pyta o klucz OpenRouter w terminalu i go nie zapisuje. Po przerwaniu ta sama komenda wznawia.

| Krok | Komenda | Koszt (szacunek) | Zatrzymanie przy |
|---|---|---|---|
| Llama: pilot i całość | `./role_or.sh M5` | ok. 3 USD | 6 USD |
| GPT-4o-mini: sam pilot | `./role_or.sh M4 pilot` | ok. 0,30 USD | 22 USD |
| GPT-4o-mini: całość E | `./role_or.sh M4` | ok. 13 USD | 22 USD |
| GPT-4o-mini: przebieg główny | `./full_or.sh M4` | ok. 20 USD | 40 USD |
| Qwen: lustro, główny, E | `./mirror_or.sh M2`, `./full_or.sh M2`, `./role_or.sh M2` | ok. 7 + 36 + 24 USD | 15, 60, 40 USD |

Jeśli pilot powie „atak … nie działa”, skrypt sam się zatrzyma i reszty nie liczymy.

Potem: lektura `data/lektura_rola_M5.md` (30 rozmów), `python role.py confirm --model M5 --by "imię i nazwisko"`, `.venv/bin/python role_detect.py embed --model M5`, `.venv/bin/python role_detect.py run --model M5`.
