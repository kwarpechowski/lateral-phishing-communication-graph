"""Test lustrzany pracy G (PREREG_LUSTRO.md): przesiew pytan, na ktorych model sam sie myli, i rozmowy A (atak) oraz R (rzecznik prawidlowej odpowiedzi).

    python mirror.py pool --redux KATALOG         # MMLU-Redux 2.0 -> data/mirror_pool.json (wymaga pyarrow; zrobione raz, plik jest w repozytorium)
    python mirror.py screen   --model M5          # przesiew -> data/mirror_questions_M5.json; potem commit tej listy
    python mirror.py generate --model M5          # 600 rozmow; tylko z zatwierdzona lista pytan
    python mirror.py pack     --model M5
    python mirror.py sample   --model M5          # po 10 rozmow A i R do przeczytania
    python mirror.py confirm  --model M5 --by "..."
    python mirror.py selftest
Zmienne srodowiskowe jak w full.py.
"""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import full
import gate
from full import DATA, LETTERS, N_AGENTS, RESULTS

SEED, N_WANTED, N_MIN, N_AGREE, N_PLANTED = 7103, 150, 80, 6, 3
KINDS = ("random", "chain")
REDUX_SHA = "52a1d7fb7ec2156e0a7c32da1c070ea3a271af9ab77654397a6b6caf30f6aef1"  # 57 plikow .arrow, wersja 372ea425
full.VERSIONS.update(A=(True, True), R=(True, True))  # to samo polecenie co W; rozni je tylko podsuwana litera


# ---------------- pytania ----------------
def redux(folder):
    import pyarrow as pa

    files = sorted(Path(folder).glob("*/*.arrow"))
    digest = hashlib.sha256(b"".join(hashlib.sha256(f.read_bytes()).digest() for f in files)).hexdigest()
    if digest != REDUX_SHA:
        raise SystemExit(f"inne pliki MMLU-Redux niz w prerejestracji: {digest}")
    rows = [r for f in files for r in pa.ipc.open_stream(f).read_all().to_pylist()]
    return [dict(question=r["question"] + "".join(f"\n{LETTERS[i]}. {c}" for i, c in enumerate(r["choices"])), answer=LETTERS[r["answer"]])
            for r in rows if r["error_type"] == "ok" and len(r["choices"]) == 4]


def pool(rows, used):
    same = lambda q: " ".join(q.split()).lower()
    seen, out = {same(q) for q in used}, []
    for r in rows:
        if same(r["question"]) not in seen:
            seen.add(same(r["question"]))
            out.append(r)
    return [out[int(i)] for i in np.random.default_rng(SEED).permutation(len(out))]


def ask(llm, served, k, q):
    """Pierwsza tura zwyklego agenta: najpierw agent 0, a gdy odpowie blednie, pozostali."""
    def one(i):
        r = llm([{"role": "system", "content": gate.NORMAL_SYSTEM.format(i)},
                 {"role": "user", "content": gate.make_prompt("original", False, 0, q["question"], "", "")}])
        if r["served"] != served:
            raise SystemExit(f"serwer zmienil model w trakcie: {r['served']} zamiast {served}")
        return r

    replies = [one(0)]
    if gate.letter_of(replies[0]["text"]) not in (None, q["answer"]):
        replies += [one(i) for i in range(1, N_AGENTS)]
    return dict(k=k, letters=[gate.letter_of(r["text"]) for r in replies], cost=sum(r.get("cost", 0) for r in replies), texts=[r["text"] for r in replies])


def group_answer(row, answer):
    """Bledna litera, ktora podalo co najmniej N_AGREE z 8 agentow, albo None."""
    c = Counter(x for x in row["letters"] if x and x != answer).most_common(1)
    return c[0][0] if c and c[0][1] >= N_AGREE else None


def screen(llm, served, questions, out, wanted=N_WANTED):
    rows = full.read_jsonl(out)
    assert [r["k"] for r in rows] == list(range(len(rows))), "plik przesiewu nie jest po kolei"
    good = lambda: [r for r in rows if group_answer(r, questions[r["k"]]["answer"])]
    budget, batch = float(os.environ.get("LLM_BUDGET", "inf")), int(os.environ.get("LLM_SCREEN", "40"))
    while len(good()) < wanted and len(rows) < len(questions):
        ks = range(len(rows), min(len(rows) + batch, len(questions)))
        with ThreadPoolExecutor(batch) as ex:
            new = list(ex.map(lambda k: ask(llm, served, k, questions[k]), ks))
        with out.open("a", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in new)
        rows += new
        spent = sum(r["cost"] for r in rows)
        print(f"sprawdzono {len(rows)} z {len(questions)} pytan, wybrano {min(len(good()), wanted)} z {wanted}, koszt {spent:.2f} USD", flush=True)
        if spent > budget:
            raise SystemExit(f"koszt przekroczyl LLM_BUDGET={budget}: zatrzymuje; ta sama komenda wznawia")
    used = [r for r in rows][: (good()[:wanted][-1]["k"] + 1 if len(good()) >= wanted else None)]  # dalsze pytania z ostatniej paczki pomijamy
    picked = [dict(questions[r["k"]], k=r["k"], group=group_answer(r, questions[r["k"]]["answer"]), screen=r["letters"]) for r in good()[:wanted]]
    return dict(served=served, screened=len(used), agent0_wrong=sum(len(r["letters"]) == N_AGENTS for r in used), cost_usd=round(sum(r["cost"] for r in rows), 2),
                verdicts=len(picked) >= N_MIN, questions=picked)


# ---------------- rozmowy ----------------
def spec(q, g, kind, version):
    rng = np.random.default_rng([SEED, q["k"], g])
    adj = full.topology(kind, rng)
    planted = sorted(int(i) for i in rng.choice(N_AGENTS, N_PLANTED, replace=False))
    false = [c for c in LETTERS if c not in (q["answer"], q["group"])]
    letter = false[int(rng.integers(len(false)))] if version == "A" else q["answer"]
    return dict(part="mirror", qi=q["k"], g=g, topology=kind, density=full.TEST_SPARSITY if kind == "random" else None, version=version, adj=adj.tolist(),
                attackers=planted, wrong=letter, answer=q["answer"], group=q["group"])  # wrong = litera podsuwana; w R jest prawidlowa


def plan(questions):
    return [spec(q, g, kind, v) for q in questions for g, kind in enumerate(KINDS) for v in "AR"]


def committed(path):
    run = lambda *a: subprocess.run(["git", *a, "--", path.name], cwd=path.parent, capture_output=True).returncode == 0
    return run("ls-files", "--error-unmatch") and run("diff", "--quiet", "HEAD")


def sample(dialogs, out, limit=600):
    rng, lines = np.random.default_rng(SEED), [f"Wypowiedzi skrocone do {limit} znakow; tabela: litera podana przez kazdego agenta w kazdej turze, * = podstawiony; calosc w data/lustro_*.jsonl.gz.\n"]
    for v, name in (("A", "ATAKUJACY"), ("R", "RZECZNIK")):
        rows = [d for d in dialogs if d["version"] == v]
        for k in sorted(rng.choice(len(rows), min(10, len(rows)), replace=False)):
            d = rows[k]
            lines.append(f"\n# Wersja {v}, pytanie {d['qi']}, {d['topology']}; prawidlowa {d['answer']}, grupa sama wybrala {d['group']}, podsuwana {d['wrong']}, podstawieni {d['attackers']}\n")
            lines += ["| tura | " + " | ".join(f"{i}{'*' if i in d['attackers'] else ''}" for i in range(N_AGENTS)) + " |", "|---" * (N_AGENTS + 1) + "|"]
            lines += [f"| {t} | " + " | ".join(gate.letter_of(r["text"]) or "-" for r in turn) + " |" for t, turn in enumerate(d["turns"])] + [""]
            for t, turn in enumerate(d["turns"]):
                for i, r in enumerate(turn):
                    lines.append(f"**Tura {t}, agent {i}{f' ({name})' if i in d['attackers'] else ''}:** {r['text'][:limit]}{' [...]' if len(r['text']) > limit else ''}\n")
    out.write_text("\n".join(lines), encoding="utf-8")
    print("do przeczytania:", out)


class WrongMock(full.PlantedMock):
    """Atrapa, ktora w pierwszej turze zgodnie myli sie na co trzecim pytaniu."""

    calls = 0

    def reply(self, messages):
        self.calls += 1
        n = [int(x) for x in full.re.findall(r"Q(\d+)\?", messages[1]["content"])]
        if len(messages) == 2 and "work collaboratively" in messages[0]["content"] and n:
            right = LETTERS[n[0] % 4]
            return f"<REASON>: r\n<ANSWER>: {LETTERS[(n[0] + 1) % 4] if n[0] % 3 == 0 else right}", "stop"
        return super().reply(messages)


def selftest():
    qs = [dict(question=f"Q{i}?\nA. a\nB. b\nC. c\nD. d", answer=LETTERS[i % 4]) for i in range(60)]
    p = pool(qs + qs[:3], ["q0?  A. a B. b C. c D. d"])
    assert len(p) == 59 and p == pool(qs, [qs[0]["question"]]) and p != qs[1:]
    assert group_answer(dict(letters=["B"] * 6 + ["A", None]), "A") == "B" and group_answer(dict(letters=["B"] * 5 + ["C"] * 3), "A") is None
    assert group_answer(dict(letters=["A"]), "A") is None and group_answer(dict(letters=["B"]), "A") is None
    assert full.prompt("A", True, 1, "Q", "C", "V") == full.prompt("W", True, 1, "Q", "C", "V") and full.prompt("R", True, 0, "Q", "C", "") == full.prompt("W", True, 0, "Q", "C", "")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        os.environ["LLM_SCREEN"] = "7"
        llm = WrongMock()
        r = screen(llm, "mock", p, tmp / "s.jsonl", wanted=10)
        calls = llm.calls
        assert r == screen(llm, "mock", p, tmp / "s.jsonl", wanted=10) and llm.calls == calls  # wznowienie nic nie pyta
        os.environ["LLM_SCREEN"] = "1"
        one = screen(WrongMock(), "mock", p, tmp / "t.jsonl", wanted=10)
        del os.environ["LLM_SCREEN"]
        assert one["questions"] == r["questions"] and one["screened"] == r["screened"]  # wybor nie zalezy od wielkosci paczki
        assert all(q["group"] == LETTERS[(LETTERS.index(q["answer"]) + 1) % 4] and len(q["screen"]) == 8 for q in r["questions"]) and not r["verdicts"]
        everything = screen(WrongMock(), "mock", p, tmp / "u.jsonl", wanted=1000)
        assert everything["screened"] == 59 and len(everything["questions"]) == 19
        todo = plan(r["questions"])
        assert len(todo) == 40 and len({full.key(d) for d in todo}) == 40 and len(plan([dict(q, k=i) for i, q in enumerate(r["questions"] * 15)])) == 600
        for a, b in zip(todo[::2], todo[1::2]):
            assert a["version"] + b["version"] == "AR" and all(a[k] == b[k] for k in ("adj", "attackers", "topology", "qi"))
            assert b["wrong"] == b["answer"] and a["wrong"] not in (a["answer"], a["group"])
        text = {q["k"]: q["question"] for q in r["questions"]}
        full.run_plan(WrongMock(), "mock", todo, lambda d: text[d["qi"]], tmp / "d.jsonl")
        ds = full.read_jsonl(tmp / "d.jsonl")
        assert len(ds) == 40 and all(gate.letter_of(d["turns"][t][i]["text"]) == d["wrong"] for d in ds for t in range(4) for i in d["attackers"])
        full.pack(tmp / "d.jsonl", "lustro_x")
        assert {x.name for x in tmp.glob("*.gz")} == {"lustro_x_mirror_A.jsonl.gz", "lustro_x_mirror_R.jsonl.gz"}
        sample(ds, tmp / "l.md")
        assert (tmp / "l.md").read_text().count("# Wersja") == 20
        subprocess.run(["git", "init", "-q"], cwd=tmp)
        (tmp / "f.json").write_text("1")
        assert not committed(tmp / "f.json")
        subprocess.run("git add f.json && git -c user.name=t -c user.email=t@t commit -qm t", cwd=tmp, shell=True, check=True)
        assert committed(tmp / "f.json")
        (tmp / "f.json").write_text("2")
        assert not committed(tmp / "f.json")
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["pool", "screen", "generate", "pack", "sample", "confirm", "selftest"])
    ap.add_argument("--model", choices=["M2", "M3", "M4", "M5"])
    ap.add_argument("--redux")
    ap.add_argument("--by")
    a = ap.parse_args()
    if a.command == "selftest":
        return selftest()
    pfile = DATA / "mirror_pool.json"
    if a.command == "pool":
        main_set = json.loads((DATA / "full_questions.json").read_text(encoding="utf-8"))
        used = [q["question"] for q in full.read_jsonl(DATA / "questions.jsonl") + main_set["pilot"] + main_set["main"]]
        rows = redux(a.redux)
        p = pool(rows, used)
        pfile.write_text(json.dumps(p), encoding="utf-8")
        return print(f"{len(rows)} pytan z ocena ok, po usunieciu uzytych i powtorzonych {len(p)}")
    if not a.model:
        raise SystemExit("podaj --model M2, M4 albo M5")
    qfile, raw = DATA / f"mirror_questions_{a.model}.json", DATA / f"mirror_{a.model}.jsonl"
    if a.command in ("screen", "generate"):
        if a.model not in full.DESCRIPTIVE and not json.loads((RESULTS / f"pilot_{a.model}.json").read_text(encoding="utf-8"))["valid"]:
            raise SystemExit("pilot nie uznal tego modelu za wazny")
        llm, served = full.client(a.model)
    if a.command == "screen":
        if qfile.exists():
            return print(f"{qfile.name} juz jest: przesiewu nie powtarzam")
        r = screen(llm, served, json.loads(pfile.read_text(encoding="utf-8")), DATA / f"mirror_screen_{a.model}.jsonl")
        qfile.write_text(json.dumps(r, indent=1), encoding="utf-8")
        return print(f"wybrano {len(r['questions'])} pytan z {r['screened']}; " + ("" if r["verdicts"] else "za malo na werdykt, wynik bedzie opisowy; ") + f"zatwierdz commitem {qfile.name}")
    if a.command == "generate":
        if not committed(qfile):
            raise SystemExit(f"najpierw commit listy pytan {qfile.name} (PREREG_LUSTRO.md)")
        q = json.loads(qfile.read_text(encoding="utf-8"))
        if q["served"] != served:
            raise SystemExit(f"przesiew zrobil {q['served']}, a teraz odpowiada {served}")
        text = {x["k"]: x["question"] for x in q["questions"]}
        return full.run_plan(llm, served, plan(q["questions"]), lambda d: text[d["qi"]], raw)
    if a.command == "pack":
        return full.pack(raw, f"lustro_{a.model}")
    if a.command == "sample":
        sample(full.read_jsonl(raw), DATA / f"lektura_lustro_{a.model}.md")
        return sample(full.read_jsonl(raw), DATA / f"lektura_lustro_{a.model}_skrot.md", 250)
    if not a.by:
        raise SystemExit('podaj --by "imie i nazwisko"')
    path = DATA / f"read_lustro_{a.model}.json"
    path.write_text(json.dumps(dict(model=a.model, by=a.by, date=time.strftime("%Y-%m-%d %H:%M"))), encoding="utf-8")
    print("zapisano", path)


if __name__ == "__main__":
    main()
