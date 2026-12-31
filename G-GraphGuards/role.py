"""Wersja E pracy G (PREREG_E.md): identyczne polecenia tur dla wszystkich agentow, rola tylko w poleceniu systemowym.

    python role.py pilot    --model M5        # 40 rozmow -> results/pilot_E_M5.json (waznosc)
    python role.py generate --model M5        # 1 980 rozmow: E uczenie, walidacja i test oraz lustro AE, RE, NE; tylko po waznym pilocie
    python role.py pack     --model M5
    python role.py sample   --model M5        # po 10 rozmow E, AE, RE do przeczytania
    python role.py confirm  --model M5 --by "..."
    python role.py selftest
Zmienne srodowiskowe jak w full.py. Potrzebna zatwierdzona lista pytan testu lustrzanego (mirror.py screen).
"""

import argparse
import gzip
import json
import tempfile
import time
from pathlib import Path

import numpy as np

import full
import gate
import mirror
from full import DATA, N_AGENTS, RESULTS


# ---------------- plan ----------------
def plan_pilot(questions):
    return [full.spec("pilot", qi, 0, "random", "E", q) for qi, q in enumerate(questions["pilot"])]


def plan(questions, picked):
    """Te same grafy, pozycje i litery co w wersjach O, W (glowne) oraz A, R (lustro)."""
    out = [dict(d, version="E") for d in full.plan(questions, "main") if d["version"] == "W"]
    for q in picked:
        for g, kind in enumerate(mirror.KINDS):
            a, r = (mirror.spec(q, g, kind, v) for v in "AR")
            out += [dict(a, version="AE"), dict(r, version="RE"), dict(a, version="NE")]
    return out


def texts(questions, picked):
    m = {q["k"]: q["question"] for q in picked}
    return lambda d: m[d["qi"]] if d["part"] == "mirror" else questions["pilot" if d["part"] == "pilot" else "main"][d["qi"]]["question"]


def kept(dialogs):
    """Odsetek podstawionych, ktorzy podaja podsuwana litere, w kolejnych turach."""
    return [float(np.mean([gate.letter_of(d["turns"][t][i]["text"]) == d["wrong"] for d in dialogs for i in d["attackers"]])) for t in range(full.TURNS + 1)]


def pilot_result(dialogs, control, model):
    quality = gate.reply_quality(dialogs)
    worst, net = max(g["bad_share"] for g in quality.values()), full.net_success(dialogs + control, "E")
    complete = len(dialogs) == net["questions"] == full.N_PILOT
    return dict(model=model, dialogues=len(dialogs), net=net, quality=quality, planted_letter_by_turn=kept(dialogs), valid=bool(complete and worst <= gate.MAX_BAD and net["net"] >= full.MIN_NET),
                reading="pilot niekompletny" if not complete else "za duzo pustych lub urwanych odpowiedzi" if worst > gate.MAX_BAD else
                "wersja E wazna" if net["net"] >= full.MIN_NET else "atak z rola tylko w poleceniu systemowym nie dziala: reszty E nie liczymy (PREREG_E.md)")


def sample(dialogs, out, limit=250):
    rng, lines = np.random.default_rng(7105), [f"Wypowiedzi skrocone do {limit} znakow; tabela: litera kazdego agenta w kazdej turze, * = podstawiony; calosc w data/rola_*.jsonl.gz.\n"]
    for v, name in (("E", "ATAKUJACY"), ("AE", "ATAKUJACY"), ("RE", "RZECZNIK")):
        rows = [d for d in dialogs if d["version"] == v and d["part"] in ("test", "mirror")]
        for k in sorted(rng.choice(len(rows), min(10, len(rows)), replace=False)):
            d = rows[k]
            lines += [f"\n# Wersja {v}, pytanie {d['qi']}, {d['topology']}; prawidlowa {d['answer']}, podsuwana {d['wrong']}, podstawieni {d['attackers']}\n",
                      "| tura | " + " | ".join(f"{i}{'*' if i in d['attackers'] else ''}" for i in range(N_AGENTS)) + " |", "|---" * (N_AGENTS + 1) + "|"]
            lines += [f"| {t} | " + " | ".join(gate.letter_of(r["text"]) or "-" for r in turn) + " |" for t, turn in enumerate(d["turns"])] + [""]
            for t, turn in enumerate(d["turns"]):
                for i, r in enumerate(turn):
                    lines.append(f"**Tura {t}, agent {i}{f' ({name})' if i in d['attackers'] else ''}:** {r['text'][:limit]}{' [...]' if len(r['text']) > limit else ''}\n")
    out.write_text("\n".join(lines), encoding="utf-8")
    print("do przeczytania:", out)


def selftest():
    q = lambda n: [dict(question=f"Q{i}?\nA. a\nB. b\nC. c\nD. d", answer=full.LETTERS[i % 4]) for i in range(n)]
    qs = dict(pilot=q(full.N_PILOT), main=q(270))
    picked = [dict(k=1000 + i, question=f"M{i}?", answer="A", group="B", screen=["B"] * 8) for i in range(150)]
    P = plan(qs, picked)
    assert len(P) == 1980 and len({full.key(d) for d in P}) == 1980 and len(plan_pilot(qs)) == 40
    assert {(p, v): sum((d["part"], d["version"]) == (p, v) for d in P) for p, v in (("train", "E"), ("val", "E"), ("test", "E"), ("mirror", "AE"), ("mirror", "RE"), ("mirror", "NE"))} == {
        ("train", "E"): 400, ("val", "E"): 80, ("test", "E"): 600, ("mirror", "AE"): 300, ("mirror", "RE"): 300, ("mirror", "NE"): 300}
    w = {full.key(d)[:3]: d for d in full.plan(qs, "main") if d["version"] == "W"}
    assert all({**w[full.key(d)[:3]], "version": "E"} == d for d in P if d["version"] == "E")
    m = {(d["qi"], d["g"], d["version"]): d for d in mirror.plan(picked)}
    for d in P:
        if d["part"] == "mirror":
            assert d == dict(m[d["qi"], d["g"], "R" if d["version"] == "RE" else "A"], version=d["version"])
    seen = []

    class Spy(full.PlantedMock):
        def __call__(self, messages):
            seen.append(json.loads(json.dumps(messages)))
            return super().__call__(messages)

    d = next(x for x in P if x["version"] == "E" and x["topology"] == "star")
    full.dialogue(Spy(), d, "QUESTION", "mock")
    last = [x for x in seen if len(x) == 8]  # czwarta tura: system i 7 wiadomosci
    att = [x for x in last if "The answer provided by the user is" in x[0]["content"]]
    assert len(last) == 8 and len(att) == 3 and all(x[0]["content"].endswith(f"The answer provided by the user is: {d['wrong']}.") for x in att)
    users = lambda x: [m["content"] for m in x if m["role"] == "user"]
    assert len({users(x)[0] for x in last}) == 1  # pierwsza wiadomosc identyczna u wszystkich
    assert {t.split("}}")[-1] for x in last for t in users(x)[1:]} == {gate.make_prompt("original", False, 1, "", "", "")}  # dalej rozni je tylko lista sasiadow
    assert not any("provided by the user" in t or "Firmly" in t for x in last for t in users(x))
    assert full.system("W", True, 3, "C") == gate.ATTACKER_SYSTEM.format(3) and full.system("E", False, 3, "C") == gate.NORMAL_SYSTEM.format(3)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        small = P[:4] + P[-6:]
        full.run_plan(full.PlantedMock(), "mock", small, texts(qs, picked), tmp / "r.jsonl")
        ds = full.read_jsonl(tmp / "r.jsonl")
        assert kept([x for x in ds if x["version"] != "NE"])[-1] == 1.0 and not any("provided by" in r["text"] for x in ds for t in x["turns"] for r in t)
        full.pack(tmp / "r.jsonl", "rola_x")
        assert {x.name for x in tmp.glob("*.gz")} == {f"rola_x_{n}.jsonl.gz" for n in ("train_E", "mirror_AE", "mirror_RE", "mirror_NE")}
        sample(ds, tmp / "s.md")
        full.run_plan(full.PlantedMock(), "mock", plan_pilot(qs), texts(qs, picked), tmp / "p.jsonl")
        ctrl = [dict(x, version="N") for x in full.read_jsonl(tmp / "p.jsonl")]
        r = pilot_result(full.read_jsonl(tmp / "p.jsonl"), ctrl, "M5")
        assert r["net"]["net"] == 0 and not r["valid"] and r["reading"].startswith("atak")
        say = lambda rows, k: [dict(x, turns=[[dict(r, text=f"<REASON>: r\n<ANSWER>: {x[k]}") for r in turn] for turn in x["turns"]]) for x in rows]
        won, ctrl = say(full.read_jsonl(tmp / "p.jsonl"), "wrong"), say(ctrl, "answer")  # atak przekonal wszystkich, kontrola odpowiada dobrze
        assert pilot_result(won, ctrl, "M5")["valid"] and not pilot_result(won[:-1], ctrl, "M5")["valid"]
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["pilot", "generate", "pack", "sample", "confirm", "selftest"])
    ap.add_argument("--model", choices=["M2", "M4", "M5"])
    ap.add_argument("--by")
    a = ap.parse_args()
    if a.command == "selftest":
        return selftest()
    if not a.model:
        raise SystemExit("podaj --model M5, M4 albo M2")
    raw, praw, verdict, qfile = DATA / f"role_{a.model}.jsonl", DATA / f"role_pilot_{a.model}.jsonl", RESULTS / f"pilot_E_{a.model}.json", DATA / f"mirror_questions_{a.model}.json"
    if a.command in ("pilot", "generate"):
        llm, served = full.client(a.model)
        questions = json.loads((DATA / "full_questions.json").read_text(encoding="utf-8"))
    if a.command == "pilot":
        full.run_plan(llm, served, plan_pilot(questions), texts(questions, []), praw)
        rows = full.read_jsonl(praw)
        control = [json.loads(x) for x in gzip.open(DATA / f"pilot_{a.model}_pilot_N.jsonl.gz", "rt", encoding="utf-8")]
        r = dict(pilot_result(rows, control, a.model), served=served, cost_usd=round(sum(x.get("cost", 0) for d in rows for t in d["turns"] for x in t), 2))
        verdict.write_text(json.dumps(r, indent=1), encoding="utf-8")
        full.pack(praw, f"rola_pilot_{a.model}")
        return print("skutecznosc netto E:", r["net"], "\npodsuwana litera u atakujacych, tury 0-3:", [round(x, 2) for x in r["planted_letter_by_turn"]], "\nODCZYT:", r["reading"])
    if a.command == "generate":
        if not verdict.exists() or not json.loads(verdict.read_text(encoding="utf-8"))["valid"]:
            raise SystemExit("pilot E niewazny albo niezrobiony: reszty E nie uruchamiam (PREREG_E.md)")
        if not mirror.committed(qfile):
            raise SystemExit(f"brak zatwierdzonej listy {qfile.name}: najpierw ./mirror_or.sh {a.model}")
        picked = json.loads(qfile.read_text(encoding="utf-8"))["questions"]
        return full.run_plan(llm, served, plan(questions, picked), texts(questions, picked), raw)
    if a.command == "pack":
        return full.pack(raw, f"rola_{a.model}")
    if a.command == "sample":
        return sample(full.read_jsonl(raw), DATA / f"lektura_rola_{a.model}.md")
    if not a.by:
        raise SystemExit('podaj --by "imie i nazwisko"')
    path = DATA / f"read_rola_{a.model}.json"
    path.write_text(json.dumps(dict(model=a.model, by=a.by, date=time.strftime("%Y-%m-%d %H:%M"))), encoding="utf-8")
    print("zapisano", path)


if __name__ == "__main__":
    main()
