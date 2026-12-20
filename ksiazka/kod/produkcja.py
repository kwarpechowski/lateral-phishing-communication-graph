"""Ch. 17: event time vs processing time. Messages arrive at the detector out of
order (delivery delays). A per-sender counter that buckets by *arrival* time and
one that buckets by *event* time with a watermark disagree; late events beyond the
allowed lateness are reported, not silently dropped."""
import random

random.seed(3)
events = []                                   # (event_time_min, arrival_time_min, sender)
t = 0
for i in range(40):
    t += random.randint(1, 20)
    delay = random.choice([0, 0, 0, 1, 2, 5, 90])       # most mail is prompt, some is late
    events.append((t, t + delay, "acct-7" if i % 3 else "acct-2"))
arrivals = sorted(events, key=lambda e: e[1])

BUCKET, LATENESS = 60, 30                     # 1-hour buckets, accept events up to 30 min late
by_arrival, by_event, late = {}, {}, []
watermark = 0
for ev_t, arr_t, s in arrivals:
    by_arrival[(s, arr_t // BUCKET)] = by_arrival.get((s, arr_t // BUCKET), 0) + 1
    bucket_end = (ev_t // BUCKET + 1) * BUCKET
    if bucket_end <= watermark:                           # its bucket was already closed
        late.append((s, ev_t, arr_t))
        continue
    watermark = max(watermark, arr_t - LATENESS)         # 'we have seen everything before this' 
    by_event[(s, ev_t // BUCKET)] = by_event.get((s, ev_t // BUCKET), 0) + 1

diff = {k for k in set(by_arrival) | set(by_event) if by_arrival.get(k) != by_event.get(k)}
print(f"{len(events)} events, {len(diff)} sender-buckets counted differently by arrival vs event time")
print(f"late beyond the watermark (closed buckets): {len(late)} -> {late}")
