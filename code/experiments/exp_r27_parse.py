"""R27-P1: parsowanie maildira Enron bez kopii.

Jedna wiadomosc = (nadawca, znacznik czasu co do sekundy, temat, skrot tresci); odbiorcy z niej liczeni raz.
Format wyjscia jak cache parse_enron(), w data/enron_dedup/ (uzycie: ENRON_MAILDIR=data/enron_dedup/maildir).
"""

from __future__ import annotations

import email
import hashlib
import json
import sys
from collections import defaultdict
from email.utils import parsedate_to_datetime
from multiprocessing import Pool
from pathlib import Path

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE / "experiments"))
import exp_cascade_realtime_enron as EN  # noqa: E402

SRC = CODE / "data" / "enron" / "maildir"
OUT = CODE / "data" / "enron_dedup"


def one(path):
    """(klucz, nadawca, odbiorcy, kubelek) albo None; te same filtry co EN._parse_one."""
    try:
        msg = email.message_from_bytes(path.read_bytes())
        frm = str(msg.get("From") or "").strip().lower()
        to = str(msg.get("To") or "") + "," + str(msg.get("Cc") or "")
        date = msg.get("Date")
        if not frm or "@" not in frm or not date:
            return None
        dt = parsedate_to_datetime(str(date))
        b = EN._true_bucket(dt)
        rec = sorted({r.strip().lower() for r in to.split(",") if "@" in r and r.strip().lower() != frm})
        body = hashlib.md5(str(msg.get_payload()).strip().encode("utf-8", "replace")).hexdigest()
        key = (frm, int(dt.timestamp()), str(msg.get("Subject") or "").strip(), body)
        return key, frm, rec, b
    except Exception:
        return None


def main():
    paths = sorted(f for f in SRC.rglob("*") if f.is_file())
    seen: dict = {}
    n_msg = n_dropped = raw_events = 0
    with Pool(6) as pool:
        for r in pool.imap(one, paths, chunksize=256):
            if r is None:
                continue
            key, frm, rec, b = r
            n_msg += 1
            if b < 0:
                n_dropped += 1
                continue
            raw_events += len(rec)
            prev = seen.get(key)
            if prev is None:
                seen[key] = (frm, set(rec), b)
            else:
                prev[1].update(rec)
    sent = defaultdict(list)
    for frm, rec, b in seen.values():
        for x in sorted(rec):
            sent[frm].append((x, b))
    (OUT / "maildir").mkdir(parents=True, exist_ok=True)
    (OUT / "enron_realtime_parse.json").write_text(
        json.dumps({"sent": sent, "n_files": len(paths), "n_dropped": n_dropped}), encoding="utf-8")
    ev = sum(len(v) for v in sent.values())
    tri = len({(s, x, b) for s, v in sent.items() for x, b in v})
    stats = dict(files=len(paths), parsed=n_msg, unique_messages=len(seen), events_raw=raw_events, events_dedup=ev,
                 unique_triples=tri)
    (CODE / "results" / "r27_enron_parse.json").write_text(json.dumps(stats, indent=1))
    print(stats)


if __name__ == "__main__":
    main()
