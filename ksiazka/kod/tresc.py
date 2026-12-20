"""Ch. 16: a content classifier (TF-IDF + logistic regression) in two regimes.
'Tell-tale' attacks carry phishing vocabulary; 'mimicry' attacks (BEC) are drawn
from the same distribution as legitimate business mail -- including the legitimate
'our bank details changed' notices -- and differ only in whose account is named."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(8)
people = ["Anna", "Piotr", "Ewa", "Marek", "Ola", "Jan"]
topics = ["invoice 4471", "the Q3 report", "project Atlas", "the supplier contract", "the audit"]
legit_tpl = ["Hi {p}, please find attached {t}. Let me know if anything is missing.",
             "{p}, can we move the meeting about {t} to Thursday?",
             "Thanks {p}, I approved {t}. Payment goes out on Friday as usual.",
             "Dear {p}, the updated version of {t} is in the shared folder.",
             # legitimate mail also announces payment changes (new supplier account, new bank)
             "Hi {p}, note our bank details changed, please use the new account for {t}.",
             "{p}, can we settle {t} before Thursday? The account is in the attachment."]
telltale_tpl = ["URGENT {p}: your mailbox is full, verify your password here to avoid suspension.",
                "Dear user, unusual sign-in detected. Click the link to confirm your account within 24h.",
                "{p}, you have a pending document. Log in with your credentials to view {t}."]
mimicry_tpl = legit_tpl   # BEC copies ordinary business mail; only the account number is the attacker's


def sample(tpls, k):
    return [rng.choice(tpls).format(p=rng.choice(people), t=rng.choice(topics)) for _ in range(k)]


for name, attack in (("tell-tale", telltale_tpl), ("mimicry", mimicry_tpl)):
    texts = sample(legit_tpl, 900) + sample(attack, 100)
    y = np.array([0] * 900 + [1] * 100)
    Xtr, Xte, ytr, yte = train_test_split(texts, y, test_size=0.5, stratify=y, random_state=0)
    vec = TfidfVectorizer(ngram_range=(1, 2)).fit(Xtr)
    clf = LogisticRegression(max_iter=1000).fit(vec.transform(Xtr), ytr)
    auc_in = roc_auc_score(yte, clf.predict_proba(vec.transform(Xte))[:, 1])
    # transfer: train on tell-tale phishing, test on mimicry -- the realistic failure mode
    print(f"{name:<9}: AUC (same attack family) = {auc_in:.3f}")
texts_tr = sample(legit_tpl, 900) + sample(telltale_tpl, 100)
texts_te = sample(legit_tpl, 900) + sample(mimicry_tpl, 100)
y = np.array([0] * 900 + [1] * 100)
vec = TfidfVectorizer(ngram_range=(1, 2)).fit(texts_tr)
clf = LogisticRegression(max_iter=1000).fit(vec.transform(texts_tr), y)
print(f"trained on tell-tale, tested on mimicry: AUC = "
      f"{roc_auc_score(y, clf.predict_proba(vec.transform(texts_te))[:, 1]):.3f}")
