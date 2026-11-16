"""R8-X1: fix the zugner2021certified misattribution.

The doktorat bib credits Zügner & Günnemann for a paper that is actually by
Binghui Wang, Jinyuan Jia, Xiaoyu Cao (arXiv:2008.10715, KDD'21) - title
verified against the arXiv API. Zügner & Günnemann authored a different
certified-robustness paper. This script rewrites the entry under the correct
key and updates the one citation.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIB = ROOT / "doktorat" / "bibliography.bib"
TEX = ROOT / "doktorat" / "rozdzial_2_przeglad.tex"

OLD = re.compile(r"@inproceedings\{zugner2021certified,\n.*?\n\}\n", re.S)
NEW = """@inproceedings{wang2021certified,
  author    = {Wang, Binghui and Jia, Jinyuan and Cao, Xiaoyu},
  title     = {Certified Robustness of Graph Neural Networks against Adversarial Structural Perturbations},
  booktitle = {Proceedings of the 27th ACM SIGKDD Conference on Knowledge Discovery and Data Mining (KDD)},
  year      = {2021}, eprint = {2008.10715}, archivePrefix = {arXiv}}
"""

t = BIB.read_text(encoding="utf-8")
assert OLD.search(t), "nie znaleziono wpisu zugner2021certified"
t = OLD.sub(NEW, t, count=1)
BIB.write_text(t, encoding="utf-8")

x = TEX.read_text(encoding="utf-8")
assert "zugner2021certified" in x
x = x.replace("zugner2021certified", "wang2021certified")
TEX.write_text(x, encoding="utf-8")
print(
    "ok: wpis przepisany na wang2021certified (autorzy zweryfikowani w arXiv API),"
    " cytowanie zaktualizowane"
)
