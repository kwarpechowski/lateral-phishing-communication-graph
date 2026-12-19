#!/usr/bin/env python3
"""Generuje tabele LaTeX wersji czasopismowej E wylacznie z plikow wynikow.

Wejscie: ../E-Conference/code/results/round4_bootstrap.json (runda 4, B=2000).
Wyjscie: tables/tab_bstar.tex (prog b* bez bramki i z evidence gate, 95% CI bootstrap).
Uzycie: python3 E-Journal/make_tables.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "E-Conference" / "code" / "results" / "round4_bootstrap.json"
OUT = HERE / "tables"


def main() -> None:
    d = json.loads(SRC.read_text(encoding="utf-8"))
    rows = {}
    for r in d["per_landscape"]:
        rows.setdefault(r["landscape_seed"], {})[r["condition"]] = r
    paired = {p["landscape_seed"]: p for p in d["paired"]}
    lines = []
    for seed in sorted(rows, key=lambda s: rows[s]["nogate"]["rho"]):
        ng, g = rows[seed]["nogate"], rows[seed]["gate"]
        delta = ng["delta"]
        p = paired[seed]
        sig = "no" if p["covers_zero"] else "yes"
        lines.append(
            f"{ng['rho']:.1f} & {delta:.2f} & "
            f"{ng['bstar_point']:.2f} [{ng['bstar_lo']:.2f}, {ng['bstar_hi']:.2f}] & "
            f"{ng['bstar_point'] / delta:.2f} & "
            f"{g['bstar_point']:.2f} [{g['bstar_lo']:.2f}, {g['bstar_hi']:.2f}] & "
            f"{p['bstar_drop_point']:+.2f} & {sig} \\\\"
        )
    OUT.mkdir(exist_ok=True)
    (OUT / "tab_bstar.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ok: tables/tab_bstar.tex ({len(lines)} rows, B={d['B']})")


if __name__ == "__main__":
    main()
