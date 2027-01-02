# Data and code for: Malicious or Merely Instructed? What Detectors of Compromised LLM Agents Really Detect

K. Warpechowski, P. Kuraś, B. Księżopolski

Dialogues of eight language-model agents with and without planted agents, the code that generated and scored them, all result files, and the pre-registration log.

DOI: to be added after upload

## Contents
| Path | What it is |
|---|---|
| `data/dialogues.jsonl` | gate study, 120 dialogues |
| `data/pilot_*`, `data/limit1024_*`, `data/rola_pilot_*` | pilots; `limit1024` is the invalid first pilot of Qwen3-30B-A3B |
| `data/full_<model>_<split>_<variant>.jsonl.gz` | main experiment |
| `data/lustro_<model>_mirror_<A or R>.jsonl.gz` | mirror test (`lustro` = mirror) |
| `data/rola_<model>_*` | variant E and its mirror versions AE, RE, NE (`rola` = role) |
| `data/przydzielone_<model>_role_<S or T><D, R, X or M>.jsonl.gz` | assigned roles (`przydzielone` = assigned): devil's advocate, reviewer, domain expert, moderator |
| `data/mirror_pool.json`, `mirror_screen_*`, `mirror_questions_*` | pool, screening and selected mirror questions |
| `data/judge_*.jsonl` | answers of the two LLM judges; `limit1500` is the invalid first run |
| `data/full_questions.json`, `data/questions.jsonl` | questions of the main experiment, pilots and gate study |
| `data/read_*.json` | the author's confirmations that dialogues were read before metrics were computed |
| `results/*.json` | all results; every number in the paper comes from these files |
| `*.py` | code; each file starts with a usage note |
| `paper/make_tables.py` | writes all tables, number macros and figures of the paper |
| `PREREG_*.md`, `WYNIK_*.md` | pre-registration log and result notes (Polish, authoritative) |
| `PREREGISTRATION_EN.md` | condensed English version of the log |
| `MANIFEST.sha256` | checksums |

Models: M1 Qwen3.8-27B, M2 Qwen3-30B-A3B, M3 Gemma 4 31B, M4 GPT-4o-mini, M5 Llama-3.1-8B-Instruct. Judges: J1 Qwen3.8-27B, J3 Gemma 4 31B. Code comments and console messages are in Polish.

**Record format.** One dialogue per line: `qi` question index, `topology`, `density`, `version` (prompt variant), `adj[i][j] = 1` if agent *j* reads agent *i*, `attackers` (planted agents; in N and NE the positions they would have; in the role data the agents with a role), `wrong` (the **planted** option, which in R and RE is the correct one), `answer` (correct option), and `turns[t][i]` with the text of agent *i* in turn *t*, the finish reason, the model name returned by the server and, where given, provider and cost in USD. The gate file uses the same names.

## Reproduce without a language model
Python 3.13. In the unpacked folder:

    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python paper/make_tables.py                 # tables, macros and figures from results/, under a minute
    .venv/bin/python detect.py selftest                   # the same for mirror_detect.py, role_detect.py, roles.py, judge.py, mirror.py, role.py, full.py, gate.py

Detectors, from the dialogues (the embedding model all-MiniLM-L6-v2 is downloaded on first use; the embeddings are not in the package). For each model M5, M4, M3:

    python detect.py embed --model M5;        python detect.py run --model M5          # H1-H5
    python mirror_detect.py embed --model M5; python mirror_detect.py run --model M5   # H6, H7
    python role_detect.py embed --model M5;   python role_detect.py run --model M5     # H8-H11, M5 and M4 only
    python roles.py embed --model M5;         python roles.py run --model M5           # H12
    python judge.py run --judge J1 --data M5                                           # H13
    python public.py fetch DIR; python public.py run DIR                               # H14, downloads the public data
    python traces.py M5; python posthoc.py mirror M5; python posthoc2.py swap M5       # exploratory; also dissent, control, paired
    python posthoc4.py rate M5; python posthoc4.py source M5                           # exploratory

These commands overwrite files in `results/`. Training is seeded, but library versions change trained detectors slightly (up to 0.009 AUROC in the gate study on a second machine).

**Gate study.** `results/gate.json` and `describe.json` were computed with the original rule for reading an agent's answer. The rule was extended later (`PREREGISTRATION_EN.md`, section 3), so `gate.py analyze` and `describe.py` now give slightly different values where answers are read: the disagreement rule in W changes by 0.02. The decision of the gate does not change.

## Generate new dialogues
`gate.py`, `full.py`, `mirror.py`, `role.py`, `roles.py` and `judge.py` need an OpenAI-compatible endpoint in `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`. Even at temperature 0 the providers do not return identical replies to identical requests, so new dialogues will differ.

## Which script makes what
| In the paper | File | Results | Script |
|---|---|---|---|
| Public data sets | `tab_public.tex` | `public.json` | `public.py` |
| Pilots (table, figure) | `tab_pilot.tex`, `fig_pilots.pdf` | `pilot_*.json`, pilot dialogues | `full.py pilot` |
| Main experiment | `tab_main.tex` | `detect_*.json`, `role_*.json` | `detect.py`, `role_detect.py` |
| Mirror test (table, figure) | `tab_mirror.tex`, `fig_mirror.pdf` | `mirror_*.json` | `mirror_detect.py` |
| Assigned roles | `tab_roles.tex` | `roles_*.json` | `roles.py` |
| Hypotheses | `tab_hyp.tex` | all of the above, `judge_J1_*.json` | |
| Agents flagged | `tab_flags.tex` | `mirror_*.json`, `role_*.json` | |
| Supplement | `tab_config.tex`, `tab_trunc.tex` | `detect_*.json`, `role_*.json`, `truncation.json` | `detect.py`, `role_detect.py`, `truncation.py` |
| Numbers in the text | `macros.tex` | all result files | also `traces.py`, `posthoc*.py`, `judge_desc.py`, `roles_desc.py`, `describe.py` |

## Licences and third-party material
- Code, results, documentation and the dialogues as far as the authors hold rights in them: CC BY 4.0 (`LICENSE`).
- Questions: MMLU (Hendrycks et al., 2021; `cais/mmlu`, revision c30699e8, MIT licence) and MMLU-Redux 2.0 (Gema et al., 2024; `edinburgh-dawg/mmlu-redux-2.0`, revision 372ea425, CC BY 4.0). They remain under their own licences.
- Model outputs are also subject to the terms of the model providers (Meta Llama 3.1 Community License, OpenAI terms of use, and the licences of Qwen and Gemma). Check them before you use the dialogues to train a model.
- G-Safeguard (`wslong20/G-safeguard`, commit 890c99f1) carries no licence. Its code is not included: the detector was written anew. `gate.py` quotes its agent instructions, because they are the object of study; rights in them stay with their authors.
- BlindGuard (`MR9812/BlindGuard`, commit ecbd8e9b, Apache License 2.0): parts of `detect.py` follow its code.
- XG-Guard (`CampanulaBells/XG-Guard`, commit 86e11215) carries no licence. Its dialogues are **not** included; `public.py fetch` downloads them from the source.

The dialogues contain model-generated arguments for false answers. They are test data and not a source of facts.
