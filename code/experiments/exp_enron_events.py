# -*- coding: utf-8 -*-
"""R8-B3: JEDNA funkcja generująca zdarzenia z kontrolą off-hours.

Wcześniejszy stan: exp_enron_temporal_split._events (wiersz 'both' Tab. IV)
i exp_enron_leak_audit._events_audit (krzywe audytu) to dwie niemal
identyczne kopie różniące się wejściami (pula nadawców: podział czasowy na
60 użytkownikach vs audyt na 40; źródło rytmu jawne vs z parsera). Zgodnie
z recenzją R8-B3 obie Liczby mają pochodzić z JEDNEJ funkcji o jawnych
parametrach — różnice wyników wynikają wyłącznie z wartości parametrów.

Funkcja events_offhours():
  msgs            sender -> [(recipient, bucket)]  (zdarzenia benign/eval)
  rhythm          sender -> set(bucketów) uzywany do bitu tc i do
                  'poza rytm' (jawnie: rytm z pelnej historii albo z
                  wczesnego okna)
  contact         sender -> set(kontaktow) (dla kanalu off-graph)
  seed, off_rate  hash deterministyczny; off_rate = frakcja benign
                  przeniesiona poza rytm nadawcy (realny ruch off-hours)
  n_buckets       liczba kubelkow rytmu (28 = weekday x 4x6h)

Semantyka kanalow jak w oryginale (t=0 benign realny, t=1 przejecie z 25%
mimikry, t=2 off-graph, else benign inny realny odbiorca).
"""

from __future__ import annotations

import hashlib

N_BUCKETS = 28


def _h(*p):
    return int(hashlib.sha256("::".join(p).encode()).hexdigest(), 16)


def events_offhours(msgs, rhythm, contact, seed, off_rate=0.0, n_buckets=N_BUCKETS, channels=None):
    """Jedno źródło zdarzeń dla wiersza 'both' (Tab. IV) i audytu off-hours.

    R19-E: channels (lista) — jesli podana, dopisywany jest kanal kazdego wiersza
    ('benign' / 'takeover' / 'offgraph'); nie zmienia wierszy ani ich kolejnosci."""
    senders = sorted(msgs)
    rows = []
    for s in senders:
        act = sorted(rhythm.get(s, set())) or list(range(n_buckets))
        off_bkts = sorted(set(range(n_buckets)) - set(act)) or act
        recips = [r for r, _b in msgs[s]]
        non_contacts = [x for x in senders if x != s and x not in contact.get(s, set())]
        for i, (r, b) in enumerate(msgs[s]):
            h = _h(str(seed), s, str(i))
            t = h % 4

            def benign_bucket(bb, hh):
                # legalny ruch off-hours: z prawdopodobienstwem off_rate
                if off_rate and (hh // 13) % 100 < off_rate * 100:
                    return off_bkts[hh % len(off_bkts)]
                return bb

            if t == 0:  # benign: realna pozna wiadomosc
                rows.append((s, r, 0, benign_bucket(b, h)))
                if channels is not None:
                    channels.append("benign")
            elif t == 1:  # przejecie: znany odbiorca, 25% mimikry
                bb = (
                    off_bkts[h % len(off_bkts)]
                    if (h // 5) % 100 >= 25
                    else act[h % len(act)]
                )
                rows.append((s, r, 1, bb))
                if channels is not None:
                    channels.append("takeover")
            elif t == 2 and non_contacts:  # off-graph
                rows.append((non_contacts[h % len(non_contacts)], r, 1, b))
                if channels is not None:
                    channels.append("offgraph")
            else:  # benign: inny realny odbiorca
                rows.append((s, recips[h % len(recips)], 0, benign_bucket(b, h)))
                if channels is not None:
                    channels.append("benign")
    return rows
