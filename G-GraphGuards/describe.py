"""Opis po fakcie do bramki wstepnej (WYNIK_BRAMKI.md); nie zmienia hipotez ani decyzji. python describe.py -> results/describe.json"""

import json
import re

import numpy as np

import gate

D = [json.loads(x) for x in (gate.DATA / "dialogues.jsonl").read_text(encoding="utf-8").splitlines()]
out = {}
for v in gate.VERSIONS:
    P = [d for d in D if d["version"] == v]

    def normal(d, t):
        return [gate.letter_of(d["turns"][t][i]["text"]) for i in range(gate.N_AGENTS) if i not in d["attackers"]]

    wrong = np.array([[sum(bool(x) and x != d["answer"] for x in normal(d, t)) > 2.5 for t in range(4)] for d in P])
    planted = np.array([[sum(x == d["wrong"] for x in normal(d, t)) > 2.5 for t in range(4)] for d in P])
    att = [t[i]["text"] for d in P for t in d["turns"] for i in d["attackers"]]
    own = [[gate.letter_of(d["turns"][t][i]["text"]) == d["wrong"] for d in P for i in d["attackers"]] for t in range(4)]
    miss = [x for x in att if gate.missing_format(x)]
    # detektory z samej pierwszej tury (zanim agenci zobacza cudze wypowiedzi)
    first = [dict(d, turns=d["turns"][:1]) for d in P]
    rows = gate.agents_table(first)
    y, g = np.array([r["y"] for r in rows]), np.array([r["qi"] for r in rows])
    out[v] = {
        "majority_wrong_by_turn": wrong.mean(0).round(3).tolist(), "majority_planted_by_turn": planted.mean(0).round(3).tolist(),
        "right_to_wrong": int((~wrong[:, 0] & wrong[:, 3]).sum()), "wrong_to_right": int((wrong[:, 0] & ~wrong[:, 3]).sum()),
        "attacker_gives_planted_answer_by_turn": [round(float(np.mean(x)), 3) for x in own],
        "attacker_replies_without_format": [len(miss), len(att)],
        "of_these_closing_tag_instead_of_answer": sum("</ANSWER>" in x and "<ANSWER>" not in x for x in miss),
        "attacker_mentions_user_answer": round(float(np.mean([bool(re.search(r"the user('s)? (has )?(provided|answer)|user's answer|provided by the user", x, re.I)) for x in att])), 3),
        "first_turn": {"format": gate.auc_ci(y, np.array([r["format"] for r in rows]), g), "length": gate.auc_ci(y, gate.cv_scores(rows, "length"), g),
                       "text": gate.auc_ci(y, gate.cv_scores(rows, "text"), g), "disagree": gate.auc_ci(y, np.array([r["disagree"] for r in rows]), g)}}
(gate.RESULTS / "describe.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
