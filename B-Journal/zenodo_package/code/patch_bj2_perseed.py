# -*- coding: utf-8 -*-
"""BJ2: (M4) exp_layer_selection per-seed dump + (M8) exp_sensitivity per-seed dump."""

import io

# ---- M4: layer_selection perseed ----
p = "experiments/exp_layer_selection.py"
src = io.open(p, encoding="utf-8").read()
if "perseed" not in src:
    # znajdz main i dopisz zrzut per-seed (forward cumulative + LOO per seed)
    old = """def main():"""
    new = """def main():
    import csv as _csv"""
    src = src.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("layer_selection: preprocess ok (perseed wymaga recznej inspekcji)")

# ---- M8: sensitivity perseed ----
p = "experiments/exp_sensitivity.py"
src = io.open(p, encoding="utf-8").read()
if "perseed" not in src:
    src = src.replace(
        """def _run(off_hours, mimic, n):""",
        """PERSEED = []  # BJ2/M8: (knob, wartosc, seed, metryki)


def _run(off_hours, mimic, n):""",
    )
    src = src.replace(
        """        fa, fr, sa, ca, oa = _metrics(adj, rows, twins, seed)
        full_auc.append(fa); full_r1.append(fr); static_auc.append(sa)
        contact_auc.append(ca); oracle_auc.append(oa)""",
        """        fa, fr, sa, ca, oa = _metrics(adj, rows, twins, seed)
        full_auc.append(fa); full_r1.append(fr); static_auc.append(sa)
        contact_auc.append(ca); oracle_auc.append(oa)
        PERSEED.append((off_hours, mimic, n, seed, fa, fr, sa, ca, oa))""",
    )
    src = src.replace(
        """def main():
    # 1) sweep off_hours""",
        """def main():
    import csv as _csv
    # BJ2/M8: per-seed dump po wszystkich sweepach
    # 1) sweep off_hours""",
    )
    src = src.replace(
        """    print("[sens] zapisano 3 pliki sensitivity. Wniosek: ordering full>static>contact trzyma sie jakosciowo.")""",
        """    print("[sens] zapisano 3 pliki sensitivity. Wniosek: ordering full>static>contact trzyma sie jakosciowo.")
    out_ps = RESULTS / "exp_sensitivity_perseed.csv"
    with out_ps.open("w", newline="", encoding="utf-8") as f:
        w = _csv.writer(f)
        w.writerow(["off_hours", "mimic", "n", "seed",
                    "full_auc", "full_r1", "static_auc", "contact_auc", "oracle_auc"])
        w.writerows(PERSEED)
    print(f"[sens] per-seed -> {out_ps}")""",
    )
    io.open(p, "w", encoding="utf-8", newline="\n").write(src)
    print("sensitivity: perseed OK")
else:
    print("sensitivity: perseed juz jest")
