"""Ch. 2: from mail headers to an event stream, a contact graph and sender rhythms.
Only headers are read (From, To, Cc, Date) -- no message bodies."""
from collections import defaultdict
from email import message_from_string
from email.utils import getaddresses, parsedate_to_datetime

RAW = [
    "From: anna@firm.pl\nTo: bartek@firm.pl, celina@firm.pl\nDate: Mon, 01 Dec 2025 09:12:00 +0100\n\nx",
    "From: bartek@firm.pl\nTo: anna@firm.pl\nDate: Mon, 01 Dec 2025 10:40:00 +0100\n\nx",
    "From: anna@firm.pl\nTo: celina@firm.pl\nCc: dawid@partner.com\nDate: Tue, 02 Dec 2025 14:05:00 +0100\n\nx",
    "From: celina@firm.pl\nTo: anna@firm.pl\nDate: Tue, 02 Dec 2025 23:55:00 +0100\n\nx",
]


def bucket(dt, hours=6):
    """Week bucket: 7 days x (24 / hours) blocks -> 0..27 for 6-hour blocks."""
    return dt.weekday() * (24 // hours) + dt.hour // hours


events = []                                  # (timestamp, sender, recipient, bucket)
for raw in RAW:
    m = message_from_string(raw)
    sender = getaddresses([m["From"]])[0][1]
    rcpts = [a for _, a in getaddresses(m.get_all("To", []) + m.get_all("Cc", []))]
    dt = parsedate_to_datetime(m["Date"])
    for r in rcpts:
        events.append((dt, sender, r, bucket(dt)))
events.sort()                                # frozen total order: time, then sender, recipient

contacts = defaultdict(set)
rhythm = defaultdict(lambda: defaultdict(int))
for dt, s, r, b in events:
    contacts[s].add(r)
    contacts[r].add(s)
    rhythm[s][b] += 1

for dt, s, r, b in events:
    print(f"{dt:%a %H:%M}  bucket {b:2d}  {s} -> {r}")
print("contacts of anna:", sorted(contacts["anna@firm.pl"]))
print("rhythm of anna  :", dict(rhythm["anna@firm.pl"]))
